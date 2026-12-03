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
{talk('A struct groups related values under one name, like a form with fields: name, age, city. You define the shape once with type and struct, and then make as many values as you need. Each field has a name and a type. Fields you do not set get their zero value. Two structs of the same type can be compared with equals when all their fields can be compared. Field names with a capital first letter are visible to other packages.')}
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
{note('Always use field names in struct literals (Student{Name: "Asha"}). Positional literals break when someone adds a field.', 'tip')}
''', kw=['struct', 'fields', 'struct literal', 'zero value struct', 'anonymous struct', 'struct comparison', '%+v'])

K.lesson('pointers', 'Pointers: the address of a value', f'''
{talk('A pointer holds the address of a value, like a house address instead of the house itself. The ampersand gives you the address of a variable, and the star follows an address back to the value. Go copies values when you pass them to a function, so if you want a function to change your variable, you pass its address. Go has no pointer arithmetic, and a garbage collector frees memory for you, so pointers in Go are much safer than in C.')}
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
{table(['Code', 'Meaning'], [
    ['<code>&x</code>', 'Address of x'],
    ['<code>*p</code>', 'The value p points to'],
    ['<code>var p *int</code>', 'A pointer, nil until set'],
    ['<code>new(T)</code>', 'Pointer to a new zero T'],
    ['<code>new(42)</code>, <code>new(f())</code> (Go 1.26)', 'Pointer to a new variable holding that value'],
    ['<code>&Account{...}</code>', 'Pointer to a new struct value']])}
{note('Using a nil pointer, for example reading p.Balance when p is nil, panics with invalid memory address or nil pointer dereference. Check for nil where a pointer may be missing.', 'warn')}
''', kw=['pointer', 'address', '&', '*', 'dereference', 'new', 'new(expr)', 'Go 1.26', 'nil pointer'])

K.lesson('methods', 'Methods: functions that belong to a type', f'''
{talk('A method is a function attached to a type. You write the receiver in brackets before the name, and then call it with a dot, like acc dot Deposit. A value receiver gets a copy, so it can only read. A pointer receiver gets the address, so it can change the value. In the animation, switch between the two and watch who changes. Go is kind here: if acc is a variable, acc dot Deposit works for a pointer receiver too, because Go takes the address for you.')}
{viz('goptr')}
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
{versus('Value receiver against pointer receiver', ['Question', 'Value (r Rect)', 'Pointer (r *Rect)'], [
    ['Can change the struct', 'No, it gets a copy', 'Yes'],
    ['Cost for a big struct', 'Copies it every call', 'Copies one address'],
    ['Callable on a value in a map', 'Yes', 'No, map elements have no address'],
    ['Typical use', 'Small, read only types like time.Time', 'Most structs with state']], 'If any method needs a pointer receiver, use pointer receivers for all methods of that type.')}
''', kw=['method', 'receiver', 'value receiver', 'pointer receiver', 'constructor', 'NewX', 'method set'])

K.lesson('embed', 'Embedding: reuse by composition', f'''
{talk('Go has no classes and no inheritance. Instead you build bigger types out of smaller ones. When you write a type name inside a struct without a field name, it is embedded. Its fields and methods are promoted, so you can use them as if they belonged to the outer struct. It is like a phone that has a camera inside: you say phone dot take photo, and the phone passes it on to the camera. You can still reach the inner value by its type name.')}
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
{deep('embedding is not inheritance', '<p>An Employee is not a Person. You cannot pass an Employee where a Person is expected. When a promoted method runs, its receiver is the inner Address, not the Employee, so it cannot see Salary. What you do get is that Employee satisfies any interface that Address or Person satisfy through the promoted methods. That is composition, and Go prefers it.</p>')}
''', kw=['embedding', 'promoted fields', 'promoted methods', 'composition', 'no inheritance'])

K.lesson('tags', 'Struct tags and memory layout', f'''
{talk('A struct field can carry a tag, a small string in back quotes after the type. Packages read tags to learn how to handle the field. The most common is json, which says what name the field should have in JSON, or whether to leave it out when empty. Another detail pros care about is field order. The computer lines up fields on their natural boundaries, so badly ordered fields waste padding bytes. unsafe dot Sizeof shows the real size.')}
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
''', kw=['struct tags', 'json tags', 'omitempty', 'padding', 'alignment', 'unsafe.Sizeof'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Define a struct, fill it, read its fields.</p>',
        '<p>Pointers, methods with value and pointer receivers, constructors, embedding.</p>',
        '<p>Method sets, when to choose pointers, tags, avoiding nil pointer panics, struct comparison rules.</p>',
        '<p>Escape analysis (does a pointer push a value onto the heap), field ordering for size and cache lines, and designing zero values that are ready to use.</p>')}
{grow('Model data with structs.', 'Add behaviour with methods.', 'Design types that are cheap and safe.')}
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
