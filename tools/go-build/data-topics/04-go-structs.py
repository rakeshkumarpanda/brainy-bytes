# Data 2.1: structs, pointers and methods. Checked against the Go specification (struct types, embedded fields and
# promoted methods, pointer types, address operator, method declarations, method sets, the new builtin including the
# Go 1.26 form new(expr)), Effective Go (constructors, pointers against values) and the Go FAQ (should I define methods
# on values or pointers).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-structs')
K = Kit()

K.lesson('structs', 'Structs: your own types', f'''
<h3>The form at the doctor&rsquo;s</h3>
<p>At the doctor&rsquo;s you get a form. Surname, date of birth, allergies. These are different things, a text, a date, a list. But they belong together, since they are all about the same person. Nobody would put the surnames of all patients in one folder, the dates of birth in a second, and the allergies in a third, and hope that the order is always the same.</p>
<p>Up to now you have had loose values. A struct makes a form out of them. You design it once and then fill in as many copies as you like.</p>
{gorun('structs', """
package main

import "fmt"

type Student struct {
	Name  string
	Age   int
	City  string
	Marks []int
}

func main() {
	a := Student{Name: "Asha", Age: 10, City: "Pune"}
	var b Student
	b.Name = "Ravi"
	fmt.Println(a.Name, a.Age, b.Age, b.Marks == nil)
	fmt.Printf("%+v\\n", a)

	point := struct{ X, Y int }{3, 4}
	fmt.Println(point.X * point.Y)

	p := struct{ X, Y int }{3, 4}
	fmt.Println(point == p)
}
""", {5: 'type Student struct defines a new type with four fields.',
      13: 'A struct literal with field names. City order does not matter.',
      14: 'A zero value struct: every field is zero, "", 0 or nil.',
      17: '%+v prints field names too.',
      19: 'An anonymous struct, handy for one off data and tests.',
      23: 'Structs compare field by field when all fields are comparable.'})}
<h3>Filling in two forms</h3>
<p><code>type Student struct {{ ... }}</code> is the empty form with four fields. <code>a</code> is filled in, with the field names written next to it. The Marks have been forgotten, and this is allowed.</p>
<p><code>b</code> is an empty form. Then only the name is entered. The output shows what is in the others. Age is 0, Marks is nil. You recognise it: each field has its zero value. There is no field about which one does not know what is in it.</p>
<p>With <code>%+v</code> one gets the whole thing with the field names. <code>{{Name:Asha Age:10 City:Pune Marks:[]}}</code>. Remember this for the evenings on which you are looking for a mistake.</p>
<h3>Without a name of its own</h3>
<p>At the end there is a struct that was not given a name, only for this one use, with X and Y. One does this for something that one needs only once, in tests for instance.</p>
<p>And the comparison: two points with the same content are equal, <code>true</code>. Go compares field by field. This only works if every field can be compared. With a Student it would not, since a slice is in it. Then Go does not build it.</p>
{note('Always use field names in struct literals (Student{Name: "Asha"}). Positional literals break when someone adds a field.', 'tip')}
<h3>Which fields belong together</h3>
<p>Beginners often make one large struct with 30 fields. Look for groups. Street, town and postcode turn up everywhere together. So make an <code>Address</code> out of them and put it in as one field. If you give three values to a function again and again in the same order, then this is a struct that has not been discovered yet.</p>
<h3>Filling in with names or without</h3>
<p>One can also write <code>Student{{"Asha", 10, "Pune", nil}}</code>, without field names. This works as long as nobody touches the struct. If somebody later puts a field &ldquo;Class&rdquo; between Age and City, then nothing fits any more. If you are lucky, Go does not build it. If you are unlucky, both are texts, and from then on Asha lives in &ldquo;5B&rdquo; and attends the class &ldquo;Pune&rdquo;. With names nothing of this can happen. So with names, except for tiny things such as a point with X and Y.</p>
<h3>Assigning copies the form</h3>
<p><code>c := a</code> makes a second form with the same content. If you change <code>c.Age</code>, then <code>a.Age</code> stays. But look at the field Marks. This is a slice, a frame on a train that lies somewhere else. The frame is copied, the train is not. So <code>c.Marks[0] = 100</code> also changes the mark of a. The form has been copied, and in both copies it says, &ldquo;For the marks see cabinet 4.&rdquo; There is only one cabinet 4. If you need a true second one, you have to clone the slice as well.</p>
''', kw=['struct', 'fields', 'struct literal', 'zero value struct', 'anonymous struct', 'struct comparison', '%+v'])

K.lesson('pointers', 'Pointers: the address of a value', f'''
<h3>The photocopy and the address</h3>
<p>You have a recipe, and your aunt is to correct it. If you send her a photocopy, she can cross out in it as much as she likes. In your kitchen nothing changes. If you give her your address, she comes over and corrects the original.</p>
<p>In Go everything that you hand to a function is a photocopy. A number, a text, a whole struct. This is good, because nobody can break anything of yours. But sometimes you want the original to be changed. Then you give the address. In Go this is called a pointer.</p>
{gorun('pointers', """
package main

import "fmt"

type Account struct {
	Owner   string
	Balance int
}

func addBonus(a Account) {
	a.Balance += 100
}

func addBonusPtr(a *Account) {
	a.Balance += 100
}

func main() {
	x := 5
	p := &x
	*p = 7
	fmt.Println(x, p != nil)

	acc := Account{Owner: "Meera", Balance: 500}
	addBonus(acc)
	fmt.Println(acc.Balance)
	addBonusPtr(&acc)
	fmt.Println(acc.Balance)

	q := new(Account)
	q.Owner = "Kiran"
	fmt.Println(*q)
}
""", {10: 'Gets a copy. The change is lost when it returns.',
      14: 'Gets the address. a.Balance is short for (*a).Balance.',
      20: '&x is the address of x. p has type *int.',
      21: '*p = 7 writes through the pointer, so x becomes 7.',
      25: 'The copy is changed, acc is not: still 500.',
      27: 'Passing &acc lets the function change acc: 600.',
      30: 'new(T) gives a pointer to a zero T.'})}
<h3>Two bonuses</h3>
<p>Meera has 500. <code>addBonus(acc)</code> adds 100 to the photocopy and throws it away. 500. <code>addBonusPtr(&amp;acc)</code> gets the address, goes there, and adds 100 to the original. 600.</p>
<p>There are two signs, and they are opposites. <code>&amp;x</code> means &ldquo;where does x live?&rdquo; <code>*p</code> means &ldquo;what is at this address?&rdquo; In the first lines p gets the address of x. <code>*p = 7</code> says: go to this address and put a 7 there. After that x is 7, although nobody has written <code>x = 7</code>.</p>
<p>With a struct one may leave out the star. <code>a.Balance</code> works with a pointer as well, Go goes there by itself. This is one of the kind touches that one no longer notices after a week.</p>
{table(['Code', 'Meaning'], [
    ['<code>&x</code>', 'Address of x'],
    ['<code>*p</code>', 'The value p points to'],
    ['<code>var p *int</code>', 'A pointer, nil until set'],
    ['<code>new(T)</code>', 'Pointer to a new zero T'],
    ['<code>new(42)</code>, <code>new(f())</code> (Go 1.26)', 'Pointer to a new variable holding that value'],
    ['<code>&Account{...}</code>', 'Pointer to a new struct value']])}
<h3>The address at which nobody lives</h3>
<p>A pointer can also be empty, nil. An envelope without an address. If you try to go there, the program stops: &ldquo;nil pointer dereference&rdquo;. This is the most frequent crash in Go, and in most other languages too.</p>
<p>It mostly happens when a function gave back nil and an error, and somebody did not look at the error. So look at the slip first. And if a function of yours can get a nil, then decide what is to happen, and write it down.</p>
{note('Using a nil pointer, for example reading p.Balance when p is nil, panics with invalid memory address or nil pointer dereference. Check for nil where a pointer may be missing.', 'warn')}
<h3>When to use which</h3>
<p>Two questions are enough. Is the original to be changed? Then the address. Is the thing very large, hundreds of bytes, so that copying takes time? Then perhaps the address too. Otherwise the photocopy. Newcomers often use pointers everywhere, because they believe that this is quicker. With small things it is the other way round. The computer has to go to the address first and then come back, and somebody has to clear away later what lies there.</p>
<p>In C one could calculate with addresses, &ldquo;three houses further on, please&rdquo;, and thus end up in somebody else&rsquo;s living room. In Go this is not possible.</p>
<h3>Returning the address of something from inside</h3>
<p>In a function you create a struct and give back its address, <code>return &amp;Account{{...}}</code>. In C this would be a terrible mistake. The function has finished, its worktop has been cleared, and the address leads to somewhere where something else is lying now. In Go it is safe. The compiler sees that somebody outside still needs the thing and puts it into the big store from the outset and not on the worktop. It stays there for as long as anybody knows the address. Only when nobody knows it any longer does the garbage collector clear it away.</p>
<p>So you may write it like this without worrying. It only costs a little, since going to the store takes longer than reaching for the worktop. If you want to know what lands where, <code>go build -gcflags=-m</code> tells you. There will be a chapter on this later on.</p>
''', kw=['pointer', 'address', '&', '*', 'dereference', 'new', 'new(expr)', 'Go 1.26', 'nil pointer'])

K.lesson('methods', 'Methods: functions that belong to a type', f'''
<h3>&ldquo;Kettle, boil!&rdquo;</h3>
<p>You do not say, &ldquo;Boil: kettle.&rdquo; You say, &ldquo;Kettle, boil!&rdquo; The thing first, then what it is supposed to do. And the kettle can boil, but it cannot mow the lawn. Each thing has its own abilities.</p>
<p>A method is a function that belongs to a thing. In front of the name there is a bracket with who it belongs to, and it is called with a dot. <code>r.Area()</code>. &ldquo;Rectangle, how large are you?&rdquo;</p>
{viz('goptr')}
<h3>Copy or original, once more</h3>
<p>In the animation an account has 100, and 50 are to be paid in. First with a value receiver. Go makes a copy, the copy gets 150, the copy is thrown away. The account still has 100. Somebody has paid in 50, got a friendly nod, and the money is gone.</p>
<p>Now switch over to the pointer. The method gets the address. 150. This single star decides about it, and there is no error message if it is missing. If a method &ldquo;does not work&rdquo; although everything looks right, then look for the star first.</p>
{gorun('methods', """
package main

import "fmt"

type Rect struct {
	W, H float64
}

func (r Rect) Area() float64 {
	return r.W * r.H
}

func (r *Rect) Scale(k float64) {
	r.W *= k
	r.H *= k
}

func NewSquare(side float64) *Rect {
	return &Rect{W: side, H: side}
}

func main() {
	r := Rect{W: 3, H: 2}
	fmt.Println(r.Area())
	r.Scale(2)
	fmt.Println(r, r.Area())

	s := NewSquare(5)
	s.Scale(0.5)
	fmt.Println(s.Area())
}
""", {9: 'A value receiver: reads r, works on a copy.',
      13: 'A pointer receiver: changes the Rect it is called on.',
      18: 'A constructor is an ordinary function, by convention named NewSomething.',
      25: 'r is a variable, so Go calls (&r).Scale(2) for you.',
      29: 's is already a *Rect.'})}
<h3>Going through the rectangle</h3>
<p>A rectangle with 3 by 2 has an area of 6. <code>Scale(2)</code> makes 6 by 4 out of it, area 24. <code>Area</code> only reads, a copy is enough for it. <code>Scale</code> changes something, so it has a star.</p>
<p>Then <code>NewSquare</code>. In Go there are no constructors as in Java. One writes an ordinary function and calls it <code>New</code> something. A square with 5, made half as large, is 2.5 by 2.5, so 6.25.</p>
{versus('Value receiver against pointer receiver', ['Question', 'Value (r Rect)', 'Pointer (r *Rect)'], [
    ['Can change the struct', 'No, it gets a copy', 'Yes'],
    ['Cost for a big struct', 'Copies it every call', 'Copies one address'],
    ['Callable on a value in a map', 'Yes', 'No, map elements have no address'],
    ['Typical use', 'Small, read only types like time.Time', 'Most structs with state']], 'If any method needs a pointer receiver, use pointer receivers for all methods of that type.')}
<h3>One rule that saves you thinking</h3>
<p>If one of the methods of a type needs the star, then give it to all of them. Then nobody has to think about which one was which. And if somebody has copied your type by mistake, it is noticed sooner. Small unchangeable things such as a point in time or a colour get by without a star.</p>
<p>Methods can be attached not only to structs, by the way. <code>type Celsius float64</code> gets a method <code>Fahrenheit()</code>, and from then on every temperature can convert itself.</p>
<h3>Why the kettle is better than a loose function</h3>
<p>One could also write <code>Area(r)</code> instead of <code>r.Area()</code>. The calculation is the same. What is better about it?</p>
<p>First, one finds it. You type <code>r.</code> in the editor and see everything that a rectangle can do. With loose functions you would have to know what they are called. Second, the names do not get in each other&rsquo;s way. A circle can have an Area as well, and a flat too. And third, and this is the most important, because of it a rectangle can be used wherever &ldquo;something that has an area&rdquo; is wanted. This is the subject of the next chapter, and nearly everything that is elegant in Go is based on it.</p>
''', kw=['method', 'receiver', 'value receiver', 'pointer receiver', 'constructor', 'NewX', 'method set'])

K.lesson('embed', 'Embedding: reuse by composition', f'''
<h3>The telephone with the camera</h3>
<p>Your telephone can take photographs. It did not inherit this from a camera. Nobody says that a telephone is a kind of camera. There is one built in. You press on the telephone, and the camera inside does the work.</p>
<p>Many languages build with inheritance. A dog is an animal, an animal is a living being. It looks orderly until the penguin comes that is a bird and cannot fly. Go left this out completely. In Go one builds larger things by putting smaller ones inside.</p>
{gorun('embed', """
package main

import "fmt"

type Address struct {
	City, Pin string
}

func (a Address) Label() string {
	return a.City + " " + a.Pin
}

type Person struct {
	Name string
	Address
}

type Employee struct {
	Person
	Salary int
}

func main() {
	e := Employee{
		Person: Person{Name: "Asha", Address: Address{City: "Pune", Pin: "411001"}},
		Salary: 50000,
	}
	fmt.Println(e.Name, e.City)
	fmt.Println(e.Label())
	fmt.Println(e.Person.Address.Pin)
}
""", {15: 'Address is embedded: no field name, just the type.',
      19: 'Person is embedded in Employee, two levels deep.',
      28: 'e.Name and e.City are promoted from the embedded structs.',
      29: 'The Label method is promoted too.',
      30: 'The full path still works.'})}
<h3>Three parts in one another</h3>
<p>An Address has a town and a postcode and can print a label. A Person has a name and an Address inside. An Employee has a Person inside and a salary.</p>
<p>In <code>Person</code> it only says <code>Address</code>, without a name in front of it. This is called embedding. The effect: <code>e.City</code> works directly, although the town lies two levels deep. Go looks for it inside. <code>e.Label()</code> works as well. The employee can print an address label without anybody having written this for employees.</p>
<p>The long way is still there: <code>e.Person.Address.Pin</code>. If something exists twice, on the outside and on the inside, then the outer one wins, and through the long way one gets to the inner one.</p>
{deep('embedding is not inheritance', '<p>An Employee is not a Person. You cannot pass an Employee where a Person is expected. When a promoted method runs, its receiver is the inner Address, not the Employee, so it cannot see Salary. What you do get is that Employee satisfies any interface that Address or Person satisfy through the promoted methods. That is composition, and Go prefers it.</p>')}
<h3>The camera does not know about the telephone</h3>
<p>This is the point at which people coming from Java stumble. When the camera takes a photograph, it knows nothing about the telephone around it. It does not know the telephone number. In the same way <code>Label</code> sees only the address and never the salary. And an employee is not a person. If a function wants a Person, you have to give it <code>e.Person</code>.</p>
<p>At first this seems like a loss. After some time one notices that one can take each part out on its own, look at it and test it. With a family tree of eight levels this is not possible.</p>
<h3>A step by step look at a name</h3>
<p>You write <code>e.City</code>. Go first looks at Employee itself. There are Person and Salary, no City. Then it goes one level deeper, into Person. There are Name and Address, no City. One more level, in Address. There it is.</p>
<p>If on one level there were two fields with the same name, from two embedded structs, then Go would refuse: &ldquo;ambiguous selector&rdquo;. It does not guess. You then say which one you mean. This is the opposite of what many languages do, where a complicated rule decides and hardly anybody knows it by heart.</p>
<p>Embed when the outside really is supposed to be able to do everything the inside can. If you only want to use it, give the field a name. A house has a boiler, but one does not want to be able to say <code>house.OpenValve()</code>.</p>
''', kw=['embedding', 'promoted fields', 'promoted methods', 'composition', 'no inheritance'])

K.lesson('tags', 'Struct tags and memory layout', f'''
<h3>The sticker on the removal box</h3>
<p>On a removal box there is a sticker, &ldquo;Kitchen, fragile&rdquo;. For the box it means nothing. For the removal man it means a lot.</p>
<p>Behind a field in a struct there can be such a sticker, a tag. Go itself does not care what is on it. But packages read it.</p>
{gorun('tags', """
package main

import (
	"encoding/json"
	"fmt"
	"unsafe"
)

type Product struct {
	ID    int     `json:"id"`
	Name  string  `json:"name"`
	Price float64 `json:"price,omitempty"`
	stock int
}

type Loose struct {
	A bool
	B int64
	C bool
}

type Tight struct {
	B int64
	A bool
	C bool
}

func main() {
	b, _ := json.Marshal(Product{ID: 1, Name: "Pen", stock: 9})
	fmt.Println(string(b))
	fmt.Println(unsafe.Sizeof(Loose{}), unsafe.Sizeof(Tight{}))
}
""", {10: 'The tag tells encoding/json to call this field id.',
      12: 'omitempty: leave it out when it is zero.',
      13: 'A small first letter: not exported, so JSON ignores it.',
      16: 'bool, int64, bool: padding after each bool to line up the int64.',
      22: 'Put the big field first and the bools share one 8 byte block.',
      31: 'On 64 bit systems: 24 bytes against 16 bytes.'})}
<h3>What the JSON package reads</h3>
<p>In JSON one writes <code>id</code> in small letters, in Go the field has to be called <code>ID</code> with capitals, otherwise the package cannot see it. The sticker <code>json:"id"</code> translates between the two.</p>
<p><code>omitempty</code> on the price: if it is empty, so 0, leave it out. In the output only id and name are to be seen. The pen has no price here, and so nothing is said about it. Think about whether this is what you want. &ldquo;Costs nothing&rdquo; and &ldquo;no price known&rdquo; are two different things, like the drawer with the 0.</p>
<p><code>stock</code> begins with a small letter. It is 9, and in the JSON there is nothing of it. This is practical and dangerous. Practical, because in this way internal things stay internal. Dangerous, because somebody forgets the capital letter and searches for an hour for why a field is always missing.</p>
<h3>Packing the boot of a car</h3>
<p>The last line prints <code>24 16</code>. Two structs with the same three fields, only in a different order, and one is half as large again.</p>
<p>It is like packing a boot. The computer likes to put large things only at certain places, an 8 byte number only at places that are divisible by 8. In <code>Loose</code> there comes first a small one, 1 byte. Then the large one, which cannot start directly after it, so 7 bytes stay empty. Then another small one, and behind it again 7 bytes of air. 1 + 7 + 8 + 1 + 7 = 24.</p>
<p>In <code>Tight</code> the large one comes first, then the two small ones next to each other, then 6 bytes of air. 8 + 1 + 1 + 6 = 16.</p>
<p>With ten forms nobody needs to care. With ten million it is 80 megabytes. So do it when you have millions, and otherwise arrange the fields as one likes to read them.</p>
''', kw=['struct tags', 'json tags', 'omitempty', 'padding', 'alignment', 'unsafe.Sizeof'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Define a struct, fill it, read its fields.</p>',
        '<p>Pointers, methods with value and pointer receivers, constructors, embedding.</p>',
        '<p>Method sets, when to choose pointers, tags, avoiding nil pointer panics, struct comparison rules.</p>',
        '<p>Escape analysis (does a pointer push a value onto the heap), field ordering for size and cache lines, and designing zero values that are ready to use.</p>')}
{grow('Model data with structs.', 'Add behaviour with methods.', 'Design types that are cheap and safe.')}
<h3>A second example: the animal shelter in Tbilisi</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Nino runs an animal shelter. For each dog there is a card. Name, age, collar number, vaccinations. On the first day a volunteer writes &ldquo;Bella, 4&rdquo; and leaves the rest empty. &ldquo;Then we do not know whether she has been vaccinated,&rdquo; says Nino. &ldquo;No, look, it says 0 there.&rdquo; The cards are printed with zeros. An empty field does not exist. Nobody has to guess.</p>
<p>The vet comes on Tuesdays and needs the cards. In the first week Nino gives him copies, so that the originals do not get dirty. He enters eleven vaccinations. In the evening he throws the copies away, they are only copies. On Wednesday eleven dogs still have a 0. &ldquo;I gave them all the injection!&rdquo; says the vet. &ldquo;On paper that nobody has any more,&rdquo; says Nino.</p>
<p>From then on he gets a slip. &ldquo;The cards are in the blue cabinet, second shelf.&rdquo; He goes there and writes in the original. Once a slip is empty. Somebody had wanted to write down the place and had been called away. He stands in the corridor and does not know where to go. He comes back and asks. &ldquo;Better than writing it in some cabinet or other,&rdquo; says Nino.</p>
<p>On the back of each card it says what one can do with the dog. &ldquo;Take for a walk: look at the leash, does not change anything.&rdquo; &ldquo;Feed: enter the time.&rdquo; With the walk a glance is enough, they even take a photograph of the card with them. For feeding one has to go to the card itself.</p>
<p>For the owners who take in a dog there was a second card at first, with name, address and telephone. For the sponsors a third, for the vets a fourth. On each there was a complete address, and each was written differently. Nino has small address cards printed that are put into a transparent pocket. On the owner&rsquo;s card there is a pocket, on the vet&rsquo;s card too. If somebody asks, &ldquo;Where does the owner live?&rdquo;, nobody says, &ldquo;Please look in the pocket at the address.&rdquo; They simply read it out.</p>
<p>A new helper thinks that one could put an owner&rsquo;s card in where an address is wanted. It does not fit in the slot. &ldquo;Take it out of the pocket,&rdquo; says Nino.</p>
<p>On some fields there are little stickers. A green dot means, &ldquo;goes on the website&rdquo;. A field without a dot stays here. The website had once printed &ldquo;bites when afraid&rdquo; next to a photograph, and nobody came for Rex for four months. Then somebody took the dot off, and Nino told everybody who asked in person. He was collected on the first weekend. By a woman who was a bit afraid herself.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Without classes and inheritance one cannot build large programs.&rdquo; Kubernetes, Docker and the servers of half the internet have been built without. What one misses is mostly not the inheritance but the habit of it. If you want to draw a family tree, stop for a moment and ask what each part can do and what it is made of. A telephone is not a camera. It has one.</p>
{task('bank', 'm', 'A small bank account', '<p>Give <code>Account</code> a pointer method <code>Withdraw(n int) bool</code> that only takes the money when the balance is enough, and returns whether it did. The program should print <code>true 30</code> then <code>false 30</code>.</p>', """
package main

import "fmt"

type Account struct {
	Balance int
}

func main() {
	a := &Account{Balance: 100}
	fmt.Println(false, a.Balance)
}
""", """
package main

import "fmt"

type Account struct {
	Balance int
}

func (a *Account) Withdraw(n int) bool {
	if n > a.Balance {
		return false
	}
	a.Balance -= n
	return true
}

func main() {
	a := &Account{Balance: 100}
	ok := a.Withdraw(70)
	fmt.Println(ok, a.Balance)
	ok = a.Withdraw(50)
	fmt.Println(ok, a.Balance)
}
""", 'true 30\nfalse 30\n', 'A pointer receiver, an if for the check, and return true after subtracting.')}
''', kw=['beginner', 'expert', 'bank account'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take something from your pocket, a key ring for instance, and draw it as a struct. What fields does it have? Is there something inside that is a thing of its own? What can it do, and does it change when doing so?</p>
<p>Then say what this prints: a method with a value receiver adds 10 to an account with 50, twice. And with a pointer receiver? 50 and 70. If you hesitated over the first one, think of the vet with the copies.</p>
{recap([
    '<b>Structs</b> group named fields. Unset fields are zero. Use field names in literals.',
    '<b>Pointers</b>: &x gives the address, *p the value. Pass pointers to let functions change things. new(T), and new(expr) since Go 1.26.',
    '<b>Methods</b>: value receivers read a copy, pointer receivers change the original. Be consistent per type.',
    '<b>Embedding</b> promotes fields and methods. It is composition, not inheritance.',
    '<b>Tags</b> guide packages like encoding/json. Field order changes the size because of padding.'],
    'Data 2.2: interfaces.')}
''', kw=['summary'])

K.quiz('e', 'What is the zero value of a struct?', ['nil', 'Every field set to its zero value', 'An error', 'Empty braces only'], 1, 'Field by field.', 'Each field gets its own zero value.')
K.quiz('e', 'What does &x give?', ['The value of x', 'The address of x', 'A copy of x', 'x doubled'], 1, 'Address of.', '& takes the address.')
K.quiz('e', 'How does Go reuse code between types?', ['Inheritance', 'Embedding and interfaces', 'Macros', 'Templates'], 1, 'Composition.', 'Go has no classes or inheritance.')
K.quiz('e', 'Which receiver can change the struct?', ['Value receiver', 'Pointer receiver', 'Both', 'Neither'], 1, 'Needs the address.', 'A value receiver changes only a copy.')
K.quiz('m', 'acc is a variable and Deposit has a pointer receiver. Does acc.Deposit(5) work?', ['No, write (&acc).Deposit', 'Yes, Go takes the address automatically', 'Only with new', 'Only in Go 1.26'], 1, 'Addressable.', 'Go rewrites it to (&acc).Deposit(5).')
K.quiz('m', 'What happens when you read p.Name and p is a nil *Person?', ['Returns ""', 'Panics: nil pointer dereference', 'Compile error', 'Returns nil'], 1, 'Nothing to follow.', 'Check for nil first.')
K.quiz('m', 'What does the json tag omitempty do?', ['Hides the field always', 'Leaves the field out when it has its zero value', 'Makes it required', 'Renames it to empty'], 1, 'Skip empty.', 'Zero values are not written.')
K.quiz('m', 'Employee embeds Person which has Name. How do you read the name?', ['e.Person.Name only', 'e.Name or e.Person.Name', 'e->Name', 'Name(e)'], 1, 'Promoted.', 'Embedded fields are promoted.')
K.quiz('h', 'What does new(42) do in Go 1.26 and newer?', ['Compile error', 'Returns a *int pointing to a new variable holding 42', 'Allocates 42 bytes', 'Makes a slice of 42'], 1, 'new(expr).', 'Go 1.26 lets new take an expression.')
K.quiz('h', 'Why is <code>struct{ A bool; B int64; C bool }</code> 24 bytes on 64 bit?', ['Go wastes memory', 'Padding aligns the int64 to 8 bytes', 'bools are 8 bytes', 'Tags add size'], 1, 'Alignment.', 'Reorder to B, A, C for 16 bytes.')
K.quiz('x', 'Interview: when do you choose a value receiver?', ['Never', 'Small types that should behave like values and are not changed, such as time.Time', 'Always', 'Only for interfaces'], 1, 'Value semantics.', 'Otherwise prefer pointer receivers.')

K.calc('e', 'Rect{W: 3, H: 2}.Area()?', '6', 'W times H.', ['W = 3.', 'H = 2.', eq('3 &times; 2 = 6')], check=6)
K.calc('e', 'Rect 3 by 2 after Scale(2). Area?', '24', 'Both sides double.', ['W = 6, H = 4.', 'Area = 6 &times; 4.', eq('24')], check=24)
K.calc('m', 'NewSquare(5) then Scale(0.5). Area?', '6.25', 'Side 2.5.', ['5 &times; 0.5 = 2.5.', '2.5 &times; 2.5.', eq('6.25')], check=6.25)
K.calc('m', 'Balance 500, then addBonus (value) and addBonusPtr (pointer), each +100. Final?', '600', 'Only the pointer one counts.', ['addBonus changes a copy.', 'addBonusPtr adds 100.', eq('500 + 100 = 600')], check=600)
K.calc('h', 'Size of <code>struct{ A bool; B int64; C bool }</code> on 64 bit?', '24', 'Pad to 8.', ['A: 1 byte plus 7 padding.', 'B: 8 bytes.', 'C: 1 byte plus 7 padding.', eq('8 + 8 + 8 = 24')], check=24)
K.calc('h', 'Size after reordering to B int64, A bool, C bool?', '16', 'The bools share a block.', ['B: 8 bytes.', 'A and C: 2 bytes.', 'Pad the end to a multiple of 8.', eq('8 + 8 = 16')], check=16)

K.must('Structs', 'type T struct { Name string }. Literals with field names. Zero value ready to use. Comparable if all fields are.')
K.must('Pointers', '&x and *p. Pass a pointer to let a function change your value. new(T), new(expr) in Go 1.26. Watch for nil.')
K.must('Methods', 'func (r T) for read only copies, func (r *T) to change. One style per type. NewT constructors.')
K.must('Embedding', 'Fields and methods are promoted. It is composition, not inheritance.')
K.must('Tags and layout', 'json:"name,omitempty". Unexported fields are skipped. Order fields big to small to save padding.')

T = K.topic(
    slug='go-structs', topic='go-structs', step=(2, 'Types and behaviour', 'go-d2', 'Structs, pointers, methods, interfaces and errors.', 'Intermediate'),
    title='Structs, pointers and methods', short='Structs and methods', badge='2.1', minutes=50,
    lead='Make your own types with structs, share and change values through pointers, add behaviour with methods, and build bigger types by embedding.',
    desc='Go structs, fields, struct literal, anonymous struct, pointers, address operator, dereference, new, new(expr) Go 1.26, nil pointer, methods, value receiver, pointer receiver, constructors, embedding, promoted methods, struct tags, json tags, padding, alignment',
    summary='Structs, pointers, value and pointer receivers, embedding and tags.',
    keywords=['struct', 'pointer', 'method', 'receiver', 'embedding'],
    recap='<p>Structs hold your data, pointers let functions change it, methods add behaviour, and embedding builds bigger types without inheritance.</p>',
    added='2026-12-03')
