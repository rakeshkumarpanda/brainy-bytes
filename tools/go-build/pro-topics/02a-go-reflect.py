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
<h3>A box without a label</h3>
<p>At a left luggage office somebody hands in a box. &ldquo;What is in it?&rdquo; &ldquo;No idea, it belongs to my uncle.&rdquo; The person at the counter can do nothing with it as long as they know nothing. So they shake it, weigh it, and look at the shape. &ldquo;Heavy, round, something is rattling.&rdquo; They may open it carefully and see: ah, a clock.</p>
<p>Normally Go knows what is in each box before the program has even started. This is what types are for. But some functions have to work with things that did not yet exist when they were written. <code>fmt.Println</code> was written in 2009. It prints your <code>Order</code> from today. <code>json.Marshal</code> turns every struct in the world into text. How do they do that? They open the box while the program is running, and have a look. This is called reflection.</p>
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
<h3>Six boxes on the counter</h3>
<p><code>reflect.TypeOf</code> says what it is. <code>reflect.ValueOf</code> gives the content. And <code>Kind</code> says what basic shape it has.</p>
<p>Look at the first two lines. 42 is an <code>int</code>, of the kind <code>int</code>. Rupees is <code>main.Rupees</code>, but also of the kind <code>int</code>. The type is the name on the birth certificate. The kind is what it is made of. If you write a function that is supposed to deal with all whole numbers, then ask for the kind. Otherwise you would have to know every name that somebody somewhere in the world gives to a number.</p>
<p><code>[]string</code> has the kind slice, <code>Order</code> has struct, <code>*Order</code> has ptr.</p>
<p>After that <code>v.Int()+50</code>. The 250 is taken out and 50 is added, 300. <code>v.Int()</code> always gives an int64, no matter how large the integer was before. And <code>v.Interface().(Rupees)</code> packs it up again and hands back a normal Go value. This is the way back out of the workshop.</p>
{table(['Idea', 'Means', 'Example'], [
    ['Type', 'The full type, with its name and package', '<code>main.Rupees</code>, <code>[]string</code>'],
    ['Kind', 'The basic shape, one of about 26 values', '<code>reflect.Int</code>, <code>reflect.Struct</code>, <code>reflect.Pointer</code>'],
    ['Value', 'The data, with methods like Int, String, Len, Field', '<code>v.Int()</code>, <code>v.Len()</code>'],
    ['Interface()', 'Back from a Value to a normal Go value', '<code>v.Interface().(Rupees)</code>']])}
{deep('the three laws of reflection', '<p>Rob Pike summed reflection up in three rules in the Go blog post The Laws of Reflection. One: reflection goes from an interface value to a reflection object (TypeOf and ValueOf take an <code>any</code>). Two: it goes back again with <code>Interface()</code>. Three: to change a value through reflection, the value must be settable, which means you reached it through a pointer.</p>')}
<h3>What the third law is really about</h3>
<p>The three laws sound like a lecture hall. The first two say: you can go in and come out again. The third is the only one over which people trip in everyday life. You may only change something through reflection if you have the original in your hand. We come to that in the lesson after next.</p>
<h3>Why fmt knows what to do</h3>
<p>Follow <code>fmt.Println(order)</code> for a moment. It gets an <code>any</code>. First it asks quickly, without reflection: is it a string, an int, a bool? This is a type switch, fast, and it settles nine out of ten cases. Then: do you have a method <code>String()</code>? If so, take that. And only if none of this fits does it take out reflection, goes through the fields one after the other, and prints curly brackets around them.</p>
<p>This is a pattern for good code with reflection. The usual cases on the short way, and only the unknown ones on the long one. If you write something with reflection yourself, then put the two or three frequent types in front in a type switch. It is often ten times faster and costs six lines.</p>
''', kw=['reflection', 'reflect.TypeOf', 'reflect.ValueOf', 'Kind', 'reflect.Type', 'reflect.Value', 'laws of reflection'])

K.lesson('tags', 'Struct tags and a tiny validator', f'''
<h3>The label in the collar</h3>
<p>In a jacket there is a small piece of cloth with &ldquo;30 degrees, do not tumble&rdquo;. It changes nothing about the jacket. You can wear it for years without ever reading it. But the person at the laundry reads it and acts on it.</p>
<p>In Go one can sew such a label onto each field of a struct. It is called a tag and stands in back quotes after the type. <code>json:"name"</code> is for the package json, &ldquo;on the outside this is called name&rdquo;. <code>validate:"required,min=3"</code> is for whoever checks. The compiler does not understand it. It only keeps it. Somebody has to read it, and for this one needs reflection.</p>
{viz('govalid')}
<h3>Checking a form</h3>
<p>In the animation a registration is checked. Four fields, each with a type, a label and a value.</p>
<p>Name has &ldquo;Al&rdquo; and the label <code>required,min=3</code>. There is something there, fine. But it is only two letters long. The first problem. Email is empty and required. The second. Age is 15 with a minimum of 18. The third. Ref has no label, and so it is skipped.</p>
<p>Now enter other values, and give Ref a label, <code>required</code> for instance. You will see that the function does not have to be changed for this. It knows nothing about names or emails. It only knows, &ldquo;Take each field, read the label, do what it says.&rdquo;</p>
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
<h3>The same thing in 40 lines</h3>
<p><code>v.Fields()</code> goes through all the fields and gives you two things at a time: what the field is, and what is in it. <code>f.Tag.Get("validate")</code> reads the label. Then it is taken apart at the comma, and each rule at the equals sign.</p>
<p><code>min</code> means something different depending on the type. With a text it is the number of letters, with a number the number itself. This is why it asks for the <code>Kind</code>. You see here what working with reflection is like: a lot of case distinctions, since you know nothing beforehand.</p>
<p>The output for Asha is <code>[]</code>, no problems. For Al there are three. After that the program lists all the fields with their labels. Such a list is how some programs write their own documentation.</p>
{note('Tags are only text. A typo such as <code>valdate:"required"</code> compiles fine and is silently ignored. <code>go vet</code> checks that tags follow the <code>key:"value"</code> format, but not that the key is one your library knows.', 'warn')}
<h3>The spelling mistake that nobody reports</h3>
<p>A tag is only a text. If you write <code>jsn:"name"</code>, then nothing happens. No error, not when compiling and not when running. The label is simply for somebody who does not exist. The field then appears under its Go name, &ldquo;Name&rdquo; instead of &ldquo;name&rdquo;, and the other side does not find it. <code>go vet</code> knows the usual labels and checks how they are written. This is one more reason to let it run each time.</p>
<h3>Several labels on one field</h3>
<p>A field can have several, separated by a space. <code>json:"email" db:"email_address" validate:"required"</code>. Each package looks for its own word and ignores the others. In this way one struct can be known in three places under three names.</p>
<p>This is practical, and one should not overdo it. If the struct for the database is also the one for the answer to the outside, then one day somebody adds <code>PasswordHash</code>, forgets the <code>json:"-"</code>, and the hash is in every answer. Two structs, one for inside, one for outside, and ten lines that translate between them. These ten lines are the best paid ones in many projects.</p>
''', kw=['struct tags', 'StructTag.Get', 'Type.Fields', 'Value.Fields', 'Go 1.26', 'reflect.TypeFor', 'validator', 'IsZero'])

K.lesson('set', 'Changing values and calling methods', f'''
<h3>Filling in the photocopy</h3>
<p>You are asked to correct your address on a form. They give you a photocopy. You cross it out, write the new one, hand it back. Nothing has changed, since the original is lying in the cabinet. Any reasonable official would say, &ldquo;It is no use writing on this one. You need the original.&rdquo;</p>
<p>Go does precisely this. If you give a struct to <code>reflect.ValueOf</code>, then it arrives as a copy, as always in Go. Writing into it would be pointless, and so it refuses, with a panic. If you give a pointer, then with <code>Elem()</code> you can go to where it points, and there is the original.</p>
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
<h3>A function that fills any settings</h3>
<p><code>load</code> gets a pointer to any struct, and a map with texts, as they come from the environment variables. For each field it looks whether there is a text for it. Then it converts it, depending on the kind: text stays text, for int there is Atoi, for bool the comparison with &ldquo;true&rdquo;.</p>
<p><code>{{Port:8080 Host:localhost Debug:true Workers:0}} &lt;nil&gt;</code>. Three were filled, for Workers there was nothing, so it stays 0.</p>
<p>The second line: somebody passed the struct instead of a pointer. <code>need a pointer to a struct</code>. A good function checks this and says what is wrong. Without the check there would be a panic with a text that hardly anyone understands. The third: &ldquo;four&rdquo; is not a number, and it says which field it was.</p>
<p><code>false true</code>: the copy cannot be changed, the original can. Then the method <code>Addr</code> is looked up by its name, as a text, and called. And in the last line there is the panic, caught by recover: <code>using unaddressable value</code>. If you ever see this phrase, then you now know what it means: you are writing on the photocopy.</p>
{versus('Reflection against generics and type switches', ['Question', 'Reflection', 'Generics or a type switch'], [
    ['When are type errors found?', 'At run time, as panics or errors', 'At compile time'],
    ['Speed', 'Slower, often 10 to 100 times for simple field access', 'As fast as normal code'],
    ['Works on unknown struct fields', 'Yes', 'No'],
    ['Best for', 'Encoders, ORMs, validators, config loaders', 'Containers, algorithms, a fixed set of types']])}
<h3>What it costs</h3>
<p>Two things. Speed, often 10 to 100 times slower for one access to a field. With settings that are read once when starting this does not matter at all. In a loop with ten million rounds it does.</p>
<p>The second weighs more. Mistakes come later. If you write <code>c.Prot</code> in normal code, then the compiler says so within a second. If you write <code>FieldByName("Prot")</code>, then the program says so, some day, to a customer.</p>
<p>So the order is: normal code. If this is not enough, an interface. Then generics. And reflection if you really do not know the struct beforehand. In most projects one never writes it oneself, but uses packages every day that do.</p>
<h3>Finding methods by their name</h3>
<p><code>MethodByName("Addr")</code> finds a method through a text. With this one can build a program in which somebody types the name of a command and the method of that name runs. It looks elegant. But the compiler has a problem with it. Normally when building it throws out everything that nobody calls. If somebody can call any method by its name, then it cannot know that, and so it keeps all of them. The program becomes noticeably larger.</p>
<p>A <code>map[string]func()</code> with the names and the functions does the same thing. It is written by hand, one sees at a glance what there is, and nobody from outside can call something that was not meant for them. Before you take reflection, always ask whether a map would be enough.</p>
''', kw=['settable', 'CanSet', 'Elem', 'addressable', 'SetString', 'SetInt', 'MethodByName', 'Call', 'reflection cost', 'panic'])

K.lesson('unsafe', 'The unsafe package', f'''
<h3>Behind the cover of the fuse box</h3>
<p>There is a cover on it, with a yellow triangle. Behind it lie bare wires. An electrician may go in there, with the right tool and after having switched it off. For everybody else the cover is the reason why nobody gets hurt in the house.</p>
<p>The types in Go are such a cover. The package <code>unsafe</code> takes it off. One can count bytes, see where which field lies, and look at the same memory under two different names. The name was chosen like this on purpose. Whoever reads <code>unsafe</code> in a review should stop and ask.</p>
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
<h3>Gaps in the struct</h3>
<p>Both structs have the same three fields: two bools with 1 byte and one int64 with 8. Together 10 bytes. But <code>Loose</code> takes 24 and <code>Tight</code> 16.</p>
<p>The processor likes to fetch an int64 only from addresses that can be divided by 8. In Loose there is a bool first, 1 byte, then 7 bytes of gap, then the int64, then a bool, and another 7 of gap. In Tight the large one is in front, the two small ones share the rest. <code>offset of B in Loose: 8</code> proves it. B does not begin at 1 but at 8.</p>
<p>With one struct this does not matter. With 100 million of them it is 800 megabytes. Large fields first, small ones at the end, costs nothing.</p>
<h3>Two names for the same memory</h3>
<p>Normally <code>[]byte(s)</code> makes a copy. Here the bytes of &ldquo;namaste&rdquo; are looked at without copying, <code>[110 97 109 97]</code>, n a m a. That is quick.</p>
<p>And now the dangerous thing. <code>view</code> is a string that shares its memory with the slice <code>raw</code>. Then somebody changes <code>raw[0]</code> to C. And <code>view</code> is suddenly &ldquo;Chai&rdquo;, although strings in Go can never change. Everybody relies on this. Maps rely on it. If such a string is a key in a map and it changes, then the map no longer finds it, although it is in there. There is no error message. <code>safe</code>, the normal copy, still says &ldquo;chai&rdquo;.</p>
{steps('Rules for unsafe code', ['Measure first. Most programs never need it.', 'Use only the patterns listed in the unsafe.Pointer documentation.', 'Never change bytes that a string made with unsafe.String still points to.', 'Prefer unsafe.Slice, unsafe.String, StringData and SliceData over pointer arithmetic.', 'Run go vet, which reports some invalid unsafe.Pointer conversions.', 'Keep it in one small function with tests, and comment why it is needed.'])}
{see('golang', 'go-structs', 'Struct layout and padding', 'The structs chapter shows why field order changes the size of a struct.')}
''', kw=['unsafe', 'unsafe.Sizeof', 'unsafe.Offsetof', 'unsafe.Alignof', 'unsafe.Pointer', 'unsafe.String', 'unsafe.Slice', 'StringData', 'zero copy', 'padding'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>TypeOf, ValueOf and Kind. Read struct tags.</p>',
        '<p>Walk fields with Fields, check IsZero, build a small validator.</p>',
        '<p>Settable values through pointers, MethodByName and Call, knowing when generics are the better tool.</p>',
        '<p>Write encoders and ORMs, cache reflect lookups per type for speed, use unsafe only behind benchmarks.</p>')}
{grow('Look inside values.', 'Change them safely.', 'Build libraries.')}
<h3>Generating instead of asking</h3>
<p>There is a third way between &ldquo;writing everything by hand&rdquo; and reflection. A tool reads your structs once when building, and writes normal Go code from them. This code contains no reflection any more, is fast, and the compiler checks it. You have seen it with gRPC. sqlc does this for databases, and there are packages that do it for JSON.</p>
<p>When is it worth it? Say that you decode 20,000 JSON objects per second, and with reflection one takes 8 millionths of a second. This is 160 thousandths per second, so 16 percent of a core. Generated code would take perhaps a quarter of it. You save 12 percent of one core. With one machine nobody cares. With 300 it is worth a discussion. With 200 objects per second it is 0.16 percent, and the discussion costs more than it will ever save.</p>
<h3>A second example: the mending shop of Dalia Petrauskienė</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Vilnius Dalia Petrauskienė has a shop where clothes are mended. For the first few years she only took trousers. She knew trousers. She could mend them with her eyes closed, in ten minutes.</p>
<p>Then somebody came with something in a bag. &ldquo;It belonged to my grandmother. I do not know what it is.&rdquo; Dalia laid it on the table. First she felt it. Wool. Then the shape: two holes at the top, one large one at the bottom. &ldquo;A garment for the upper body.&rdquo; What it was called she did not know. The customer rang up his aunt. It was called a liemenė. &ldquo;The name does not help me,&rdquo; said Dalia. &ldquo;I needed to know that it is wool and has seams at the side.&rdquo; For this piece she took two hours and not ten minutes, because she had to look at everything first.</p>
<p>After this more people came with things she did not know. She began to look for the label in the collar. &ldquo;30 degrees&rdquo;, &ldquo;do not iron&rdquo;. In one jacket somebody had sewn in a label of their own, &ldquo;tight at the left shoulder&rdquo;. She made it a rule: before anything else, read each label and do what it says. If there is none, leave it as it is. With this one rule even her new assistant could deal with garments he had never seen. Once a label said &ldquo;do nto iron&rdquo;. He did not understand it, thought that it was probably a brand, and ironed.</p>
<p>For a wedding a woman sent a photograph of her dress by post, with crosses in red pencil where it was too wide. Dalia was fond of telling this story. &ldquo;What am I supposed to do with it? Shall I sew the photograph?&rdquo; She rang up. &ldquo;I need the dress.&rdquo;</p>
<p>There is one thing that she does herself and never lets the assistant do. In very old coats she sometimes opens the lining and sews directly on the inner fabric, without a pattern, since from outside one cannot get there. It is quicker. But if the thread catches something else inside, then nothing can be seen. The coat looks perfect, and in the winter after next the sleeve falls off. &ldquo;How often do you do it?&rdquo; asked the assistant. &ldquo;Four times in twenty years. And each time I put a slip of paper in it that says what I did.&rdquo;</p>
<p>And she still does the trousers. When the assistant wanted to go through trousers in the same way, first feel, then look for the holes, then read the label, she took them out of his hands. &ldquo;Those are trousers,&rdquo; she said. &ldquo;One can see that.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Reflection is magic, one should not touch it.&rdquo; It is not magic. It is a few functions that tell you what the compiler had known anyway. You have just written a validator in 40 lines. It is a different matter whether you should use it often. Whoever has written one once understands from then on why <code>json</code> ignores fields with a small first letter, why Unmarshal wants a pointer, and what &ldquo;unaddressable&rdquo; means. For this alone it has been worth the evening.</p>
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
<p>Take a struct of yours and say for each field the type and the kind. Where are they different?</p>
<p>Then find the mistake in each of these three. <code>json.Unmarshal(data, cfg)</code> without the ampersand. A field <code>name string</code> with the tag <code>json:"name"</code>. The tag <code>json: "name"</code> with a space after the colon. In the first the photocopy is being written on, in the second nobody from outside gets to the field, and in the third the label cannot be read. Try out which of the three <code>go vet</code> notices.</p>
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
