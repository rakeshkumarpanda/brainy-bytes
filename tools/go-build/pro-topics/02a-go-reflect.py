# Under the hood 1.3: reflection and unsafe. Checked against the reflect package docs (TypeOf, ValueOf, Kind, Elem,
# CanSet and addressability, StructTag.Get, MethodByName and Call, TypeFor added in Go 1.22), the Go 1.26 release
# notes (Type.Fields, Type.Methods, Type.Ins, Type.Outs and Value.Fields, Value.Methods iterators), the blog post
# "The Laws of Reflection", and the unsafe package docs (Sizeof, Alignof, Offsetof, the six valid unsafe.Pointer
# patterns, Slice, String, StringData and SliceData added in Go 1.17 and 1.20). Every program is a real run with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh, see

chapter('go-reflect')
K = Kit()

K.lesson('what', 'What reflection is', f'''
{talk('Normally Go knows every type when it compiles your program. Sometimes code must work with types it has never seen: encoding slash json turns any struct into text, fmt dot Println prints anything, and an ORM maps any struct to a table. These packages use reflection, which means a program looking at its own values while it runs, the way a customs officer opens a parcel to see what is inside. reflect dot TypeOf tells you the type. reflect dot ValueOf gives you the value. Kind tells you the basic shape, such as int, string, slice or struct.')}
{gorun('basics', """
package main

import (
	"fmt"
	"reflect"
)

type Rupees int

type Order struct {
	ID    int
	Items []string
}

func describe(x any) {
	t := reflect.TypeOf(x)
	v := reflect.ValueOf(x)
	fmt.Printf("%-14v kind=%-7v value=%v\\n", t, t.Kind(), v)
}

func main() {
	describe(42)
	describe(Rupees(250))
	describe("chai")
	describe([]string{"tea", "bun"})
	describe(Order{ID: 7, Items: []string{"dosa"}})
	describe(&Order{ID: 8})

	v := reflect.ValueOf(Rupees(250))
	fmt.Println(v.Int()+50, v.Type().Name(), v.Kind() == reflect.Int)

	back := v.Interface().(Rupees)
	fmt.Println(back)
}
""", {16: 'TypeOf gives the static type, such as main.Rupees.', 17: 'ValueOf gives the value inside the interface.', 18: 'Kind is the basic shape: int, string, slice, struct, ptr.', 23: 'A named type: the Type is main.Rupees but the Kind is still int.', 30: 'Int works for every integer kind and returns an int64.', 32: 'Interface turns a reflect.Value back into a normal Go value.'}, title='TypeOf, ValueOf and Kind')}
{table(['Idea', 'Means', 'Example'], [
    ['Type', 'The full type, with its name and package', '<code>main.Rupees</code>, <code>[]string</code>'],
    ['Kind', 'The basic shape, one of about 26 values', '<code>reflect.Int</code>, <code>reflect.Struct</code>, <code>reflect.Pointer</code>'],
    ['Value', 'The data, with methods like Int, String, Len, Field', '<code>v.Int()</code>, <code>v.Len()</code>'],
    ['Interface()', 'Back from a Value to a normal Go value', '<code>v.Interface().(Rupees)</code>']])}
{deep('the three laws of reflection', '<p>Rob Pike summed reflection up in three rules in the Go blog post The Laws of Reflection. One: reflection goes from an interface value to a reflection object (TypeOf and ValueOf take an <code>any</code>). Two: it goes back again with <code>Interface()</code>. Three: to change a value through reflection, the value must be settable, which means you reached it through a pointer.</p>')}
''', kw=['reflection', 'reflect.TypeOf', 'reflect.ValueOf', 'Kind', 'reflect.Type', 'reflect.Value', 'laws of reflection'])

K.lesson('tags', 'Struct tags and a tiny validator', f'''
{talk('A struct tag is a small piece of text in back quotes after a field, like json colon name. The compiler keeps it, and reflection can read it. This is how encoding slash json knows the JSON names, and how validation libraries know which fields are required. Below we build a small validator, the same idea as the popular go playground validator library. It walks every field with the Fields iterator that arrived in Go 1.26, reads the validate tag, and checks each rule. Try the animation first: type fields, tags and values, then step through the checks.')}
{viz('govalid')}
{gorun('validate', """
package main

import (
	"fmt"
	"reflect"
	"strconv"
	"strings"
)

type Signup struct {
	Name  string `validate:"required,min=3"`
	Email string `validate:"required"`
	Age   int    `validate:"min=18"`
	Ref   string
}

func validate(x any) []string {
	var problems []string
	v := reflect.ValueOf(x)
	for f, fv := range v.Fields() {
		tag := f.Tag.Get("validate")
		if tag == "" {
			continue
		}
		for rule := range strings.SplitSeq(tag, ",") {
			name, arg, _ := strings.Cut(rule, "=")
			n, _ := strconv.Atoi(arg)
			switch {
			case name == "required" && fv.IsZero():
				problems = append(problems, f.Name+" is required")
			case name == "min" && fv.Kind() == reflect.String && fv.Len() < n:
				problems = append(problems, fmt.Sprintf("%s needs at least %d letters", f.Name, n))
			case name == "min" && fv.Kind() == reflect.Int && fv.Int() < int64(n):
				problems = append(problems, fmt.Sprintf("%s must be at least %d", f.Name, n))
			}
		}
	}
	return problems
}

func main() {
	fmt.Println(validate(Signup{Name: "Asha", Email: "asha@example.com", Age: 21}))
	for _, p := range validate(Signup{Name: "Al", Age: 15}) {
		fmt.Println("-", p)
	}

	t := reflect.TypeFor[Signup]()
	for f := range t.Fields() {
		fmt.Printf("%-5s %-6v tag=%q\\n", f.Name, f.Type, f.Tag)
	}
}
""", {11: 'A struct tag: text that the compiler stores and reflection can read.', 20: 'Value.Fields (Go 1.26) gives each field and its value as an iterator.', 21: 'Read one key from the tag.', 25: 'SplitSeq (Go 1.24) gives the rules one by one without building a slice.', 29: 'IsZero is true for "", 0, false, nil and empty structs.', 47: 'TypeFor (Go 1.22) gets a Type without making a value.', 48: 'Type.Fields is the Go 1.26 iterator over struct fields.'}, title='A struct tag validator in 40 lines')}
{note('Tags are only text. A typo such as <code>valdate:"required"</code> compiles fine and is silently ignored. <code>go vet</code> checks that tags follow the <code>key:"value"</code> format, but not that the key is one your library knows.', 'warn')}
''', kw=['struct tags', 'StructTag.Get', 'Type.Fields', 'Value.Fields', 'Go 1.26', 'reflect.TypeFor', 'validator', 'IsZero'])

K.lesson('set', 'Changing values and calling methods', f'''
{talk('Reading is safe. Changing values with reflection needs one more step. When you pass a struct to ValueOf, Go gives reflection a copy, and changing a copy would be pointless, so Go refuses. Pass a pointer instead, call Elem to follow it, and now the fields are settable. This is exactly how a config loader fills your struct from environment variables, and how json dot Unmarshal fills the struct you pass with an ampersand. You can also find a method by name and call it, which is how some routers and RPC systems work.')}
{gorun('setter', """
package main

import (
	"fmt"
	"reflect"
	"strconv"
)

type Config struct {
	Port    int
	Host    string
	Debug   bool
	Workers int
}

func (c Config) Addr() string { return c.Host + ":" + strconv.Itoa(c.Port) }

// load fills any struct from text settings, the way env and flag libraries do
func load(dst any, settings map[string]string) error {
	v := reflect.ValueOf(dst)
	if v.Kind() != reflect.Pointer || v.Elem().Kind() != reflect.Struct {
		return fmt.Errorf("need a pointer to a struct, got %v", v.Type())
	}
	s := v.Elem()
	for f, fv := range s.Fields() {
		text, ok := settings[f.Name]
		if !ok {
			continue
		}
		switch fv.Kind() {
		case reflect.String:
			fv.SetString(text)
		case reflect.Int:
			n, err := strconv.Atoi(text)
			if err != nil {
				return fmt.Errorf("%s: %q is not a number", f.Name, text)
			}
			fv.SetInt(int64(n))
		case reflect.Bool:
			fv.SetBool(text == "true")
		}
	}
	return nil
}

func main() {
	var c Config
	err := load(&c, map[string]string{"Port": "8080", "Host": "localhost", "Debug": "true"})
	fmt.Printf("%+v %v\\n", c, err)

	fmt.Println(load(c, nil))
	fmt.Println(load(&c, map[string]string{"Workers": "four"}))

	v := reflect.ValueOf(c)
	fmt.Println(v.Field(0).CanSet(), reflect.ValueOf(&c).Elem().Field(0).CanSet())

	m := v.MethodByName("Addr")
	out := m.Call(nil)
	fmt.Println(out[0])

	defer func() { fmt.Println("recovered:", recover()) }()
	v.Field(0).SetInt(9090)
}
""", {19: 'One function that fills any struct. env and flag libraries work like this.', 21: "Only a pointer lets us change the caller's struct.", 24: 'Elem follows the pointer to the struct itself.', 32: 'Set methods change the real field.', 51: 'Passing the struct, not a pointer, is caught with a clear error.', 55: 'A copy cannot be set, a field reached through a pointer can.', 57: 'Find a method by its name at run time.', 58: 'Call it with a slice of argument Values.', 62: 'Setting an unaddressable value panics. Reflection moves type errors to run time.'}, title='Fill any struct from settings')}
{versus('Reflection against generics and type switches', ['Question', 'Reflection', 'Generics or a type switch'], [
    ['When are type errors found?', 'At run time, as panics or errors', 'At compile time'],
    ['Speed', 'Slower, often 10 to 100 times for simple field access', 'As fast as normal code'],
    ['Works on unknown struct fields', 'Yes', 'No'],
    ['Best for', 'Encoders, ORMs, validators, config loaders', 'Containers, algorithms, a fixed set of types']])}
''', kw=['settable', 'CanSet', 'Elem', 'addressable', 'SetString', 'SetInt', 'MethodByName', 'Call', 'reflection cost', 'panic'])

K.lesson('unsafe', 'The unsafe package', f'''
{talk('The package called unsafe lets you step outside Go\'s type rules. You can ask how many bytes a value takes, where a field sits in memory, and you can look at the bytes of a string without copying them. The Go team gives it this name on purpose: code that imports it may break on a new Go version or another processor, and a mistake corrupts memory silently. Use it only when a profiler proves that a copy really matters, inside a small, well tested function.')}
{gorun('unsafe', """
package main

import (
	"fmt"
	"unsafe"
)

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
	fmt.Println("Loose:", unsafe.Sizeof(Loose{}), "bytes, Tight:", unsafe.Sizeof(Tight{}), "bytes")
	fmt.Println("offset of B in Loose:", unsafe.Offsetof(Loose{}.B), " align of int64:", unsafe.Alignof(int64(0)))

	// Zero copy: look at the bytes of a string without copying them (Go 1.20)
	s := "namaste"
	b := unsafe.Slice(unsafe.StringData(s), len(s))
	fmt.Println(b[:4], len(b))

	// And the other way: a string view of a byte slice, valid only while the bytes never change
	raw := []byte("chai")
	view := unsafe.String(unsafe.SliceData(raw), len(raw))
	fmt.Println(view)

	// The safe copy, which is what you should normally write
	safe := string(raw)
	raw[0] = 'C'
	fmt.Println(view, safe)
}
""", {21: 'Sizeof shows padding: the same three fields take 24 or 16 bytes.', 22: 'Offsetof: where a field starts inside the struct.', 26: "StringData and Slice (Go 1.20) give the string's bytes without copying.", 31: 'A string that shares memory with the byte slice.', 36: 'Changing the bytes changes the "immutable" string too. This is the danger.'}, title='Sizes, offsets and zero copy views')}
{steps('Rules for unsafe code', ['Measure first. Most programs never need it.', 'Use only the patterns listed in the unsafe.Pointer documentation.', 'Never change bytes that a string made with unsafe.String still points to.', 'Prefer unsafe.Slice, unsafe.String, StringData and SliceData over pointer arithmetic.', 'Run go vet, which reports some invalid unsafe.Pointer conversions.', 'Keep it in one small function with tests, and comment why it is needed.'])}
{see('golang', 'go-structs', 'Struct layout and padding', 'The structs chapter shows why field order changes the size of a struct.')}
''', kw=['unsafe', 'unsafe.Sizeof', 'unsafe.Offsetof', 'unsafe.Alignof', 'unsafe.Pointer', 'unsafe.String', 'unsafe.Slice', 'StringData', 'zero copy', 'padding'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>TypeOf, ValueOf and Kind. Read struct tags.</p>',
        '<p>Walk fields with Fields, check IsZero, build a small validator.</p>',
        '<p>Settable values through pointers, MethodByName and Call, knowing when generics are the better tool.</p>',
        '<p>Write encoders and ORMs, cache reflect lookups per type for speed, use unsafe only behind benchmarks.</p>')}
{grow('Look inside values.', 'Change them safely.', 'Build libraries.')}
{task('count', 'm', 'Count the empty fields', '<p>Finish <code>empty</code> so it returns how many fields of any struct are still their zero value. It must print <code>empty: 2</code>.</p>', """
package main

import (
	"fmt"
	"reflect"
)

type Profile struct {
	Name  string
	City  string
	Age   int
	Phone string
}

func empty(x any) int {
	_ = reflect.ValueOf(x)
	return 0
}

func main() {
	fmt.Println("empty:", empty(Profile{Name: "Ravi", Age: 30}))
}
""", """
package main

import (
	"fmt"
	"reflect"
)

type Profile struct {
	Name  string
	City  string
	Age   int
	Phone string
}

func empty(x any) int {
	n := 0
	for _, fv := range reflect.ValueOf(x).Fields() {
		if fv.IsZero() {
			n++
		}
	}
	return n
}

func main() {
	fmt.Println("empty:", empty(Profile{Name: "Ravi", Age: 30}))
}
""", 'empty: 2\n', 'Range over Value.Fields and count the fields where IsZero is true.')}
''', kw=['beginner', 'expert', 'zero fields'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Reflection</b> looks at values while the program runs: TypeOf, ValueOf, Kind, Interface.',
    '<b>Struct tags</b> are text read with Tag.Get. Type.Fields and Value.Fields iterate fields since Go 1.26.',
    '<b>Changing values</b> needs a pointer and Elem. Otherwise CanSet is false and Set panics.',
    '<b>Cost</b>: slower and checked only at run time. Prefer generics when the types are known.',
    '<b>unsafe</b>: Sizeof, Offsetof, zero copy views with String and Slice. Only after measuring.'],
    'Under the hood 2.1: idiomatic design.')}
''', kw=['summary'])

K.quiz('e', 'Which package lets a Go program look at its own types while running?', ['fmt', 'reflect', 'runtime', 'types'], 1, 'reflect.', 'TypeOf and ValueOf.')
K.quiz('e', 'type Rupees int. What is the Kind of Rupees(5)?', ['Rupees', 'int', 'struct', 'named'], 1, 'Basic shape.', 'The Type is main.Rupees.')
K.quiz('e', 'Which method reads one key from a struct tag?', ['Tag.Read', 'Tag.Get', 'Tag.Lookup only', 'Field.Tag()'], 1, 'Get.', 'Lookup also says whether the key exists.')
K.quiz('m', 'Why does SetInt panic on reflect.ValueOf(cfg).Field(0)?', ['Wrong kind', 'The value is a copy, so it is not settable', 'Fields are read only', 'SetInt does not exist'], 1, 'Addressability.', 'Use reflect.ValueOf(&cfg).Elem().')
K.quiz('m', 'Which Go version added Type.Fields and Value.Fields iterators?', ['1.18', '1.22', '1.26', '1.21'], 2, 'Iterators.', 'Go 1.26, February 2026.')
K.quiz('m', 'What does IsZero report for an int field holding 0?', ['false', 'true', 'It panics', 'nil'], 1, 'Zero value.', 'Same for "", false and nil.')
K.quiz('m', 'Best tool for a function that sums a slice of any number type?', ['reflect', 'Generics', 'unsafe', 'A map of funcs'], 1, 'Known at compile time.', 'Generics are checked and fast.')
K.quiz('h', 'What does unsafe.Sizeof report for <code>struct { A bool; B int64; C bool }</code> on 64 bit?', ['10', '16', '24', '17'], 2, 'Padding.', 'Each bool is padded to 8 bytes around the int64.')
K.quiz('h', 'A string made with unsafe.String shares bytes with a slice. What happens if the slice changes?', ['A copy protects it', 'The string changes too, breaking Go\'s rule that strings never change', 'Compile error', 'Panic'], 1, 'Shared memory.', 'Only do it with bytes that never change.')
K.quiz('h', 'How do encoding/json and ORMs find field names?', ['Code generation only', 'Reflection over struct fields and tags', 'Comments', 'Variable names at runtime only'], 1, 'Reflection.', 'Many cache the result per type.')
K.quiz('x', 'Interview: your JSON encoder is slow on hot paths. What do libraries do?', ['Nothing', 'Cache reflect lookups per type or generate code ahead of time', 'Use unsafe everywhere', 'Switch to XML'], 1, 'Cache or generate.', 'Examples are easyjson style generators and per type encoder caches.')

K.calc('e', 'Loose has bool, int64, bool. Sizes with padding: 8 + 8 + 8. Total bytes?', '24', 'Add.', ['A bool is 1 byte, but B must start at a multiple of 8.', 'So A is padded to 8 bytes, and C is padded to 8 at the end.', eq('8 + 8 + 8 = 24')], check=24)
K.calc('e', 'Tight has int64, bool, bool: 8 + 1 + 1, rounded up to a multiple of 8. Total?', '16', 'Round up.', ['8 + 1 + 1 = 10.', 'Next multiple of 8.', eq('16')], check=16)
K.calc('m', 'A million Loose structs instead of Tight. Extra bytes in MB (1 MB = 1,000,000 bytes)?', '8', 'Difference times count.', ['Loose is 24 bytes, Tight is 16 bytes.', '24 &minus; 16 = 8 bytes extra each.', eq('8 &times; 1,000,000 = 8 MB')], check=8)
K.calc('m', '<code>Signup{Name: "Al", Age: 15}</code>. Name needs min 3, Email required, Age min 18. How many problems?', '3', 'Check each rule.', ['Name too short.', 'Email empty.', 'Age under 18.', eq('3')], check=3)
K.calc('h', 'Direct field access takes 1 ns and reflect access 40 ns. Time for 5 million reflect reads, in ms?', '200', 'Multiply.', ['Each reflect read takes 40 ns.', eq('5,000,000 &times; 40 ns = 200,000,000 ns'), '1 ms is 1,000,000 ns, so this is 200 ms.'], check=200)
K.calc('h', 'Same work with direct access. Time saved in ms?', '195', 'Subtract.', ['Direct reads take 1 ns each.', eq('5,000,000 &times; 1 ns = 5 ms'), eq('200 &minus; 5 = 195 ms')], check=195)

K.must('Basics', 'reflect.TypeOf(x), reflect.ValueOf(x), t.Kind(), v.Interface(), reflect.TypeFor[T]().')
K.must('Structs', 'for f, fv := range v.Fields() (Go 1.26), f.Tag.Get("json"), fv.IsZero().')
K.must('Setting', 'reflect.ValueOf(&x).Elem(), CanSet, SetString, SetInt, SetBool. A copy panics.')
K.must('Methods', 'v.MethodByName("Name").Call([]reflect.Value{...}).')
K.must('unsafe', 'Sizeof, Alignof, Offsetof, unsafe.String, unsafe.Slice, StringData, SliceData. Measure first.')

T = K.topic(
    slug='go-reflect', topic='go-reflect', step=(1, 'Under the hood', 'go-p1', 'The runtime, the GC and performance.', 'Expert'),
    title='Reflection and unsafe', short='Reflection and unsafe', badge='1.3', minutes=45,
    lead='See how encoders, validators and config loaders work with types they have never seen. Read types, values and struct tags, change values through pointers, call methods by name, and learn the few safe uses of the unsafe package.',
    desc='Go reflection with the reflect package: TypeOf, ValueOf, Kind, Interface, struct tags and Tag.Get, Type.Fields and Value.Fields iterators from Go 1.26, TypeFor, settable values, Elem, CanSet, MethodByName, Call, reflection cost against generics, and the unsafe package: Sizeof, Offsetof, Alignof, unsafe.String, unsafe.Slice, StringData, SliceData.',
    summary='Reflection basics, struct tags with a working validator, setting fields through pointers, calling methods by name, and safe use of unsafe.',
    keywords=['reflect', 'struct tags', 'Kind', 'CanSet', 'unsafe'],
    recap='<p>Reflection reads and changes values whose types are unknown at compile time. Use it for libraries, prefer generics for known types, and keep unsafe for measured hot spots.</p>',
    added='2026-12-15')
