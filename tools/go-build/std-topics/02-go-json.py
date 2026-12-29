# Standard library 1.2: JSON. Checked against the encoding/json package docs (Marshal, Unmarshal, MarshalIndent, struct
# tags with omitempty and "-", the omitzero option added in Go 1.24, case insensitive key matching in v1, numbers
# decoded into any as float64, Decoder.DisallowUnknownFields, Encoder and Decoder for streams, json.RawMessage), and
# the encoding/json/v2 package of Go 1.27 (experimental in Go 1.25 behind GOEXPERIMENT=jsonv2). The v1 and v2
# differences shown (nil slice null versus [], case sensitive names, duplicate names rejected) were run with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task, sh

chapter('go-json')
K = Kit()

K.lesson('why', 'What JSON is and why Go loves it', f'''
<h3>The form that every country understands</h3>
<p>If you send a parcel abroad, you fill in a customs form. Sender, content, weight. No matter whether you live in Peru or in Japan, the fields are the same, and somebody who does not speak your language can read it. Inside your house you organise things as you like. But as soon as something leaves the house, it goes onto the form.</p>
<p>Programs have the same problem. One is written in Go, the next in JavaScript, a third in Python. Each stores its data in its own way in memory. When they talk to each other, they write a form that everybody can read. This is nearly always JSON. Text, with names in quotation marks, a colon, and a value.</p>
<p>In Go you have structs on the inside. Turning a struct into JSON is called marshal, and the way back is called unmarshal. How a field is called on the form is written on the small sticker that you know from the chapter on structs.</p>
{viz('gojson')}
<h3>Watching field by field</h3>
<p>In the animation there is a User with five fields, and the package goes through them from top to bottom.</p>
<p>Name has a sticker saying <code>name</code>. So it is written as &ldquo;name&rdquo;. Age is 0, and the sticker says <code>omitempty</code>, &ldquo;leave it out if it is empty&rdquo;. It is left out. Email has a dash. This one is never written, no matter what is in it. City has no sticker. Then the name of the field is taken as it is, with a capital C. And password begins with a small letter. From the outside one cannot see it, so the package cannot either.</p>
<p>Untick omitempty. Now it says <code>"age":0</code>. Which one is right? It depends on what the one who reads it is supposed to think. &ldquo;Is 0 years old&rdquo; or &ldquo;We do not know&rdquo;. If both are possible in your case, then you need a pointer, <code>*int</code>. nil means unknown, and a pointer to 0 means zero.</p>
{table(['Go type', 'JSON'], [
    ['<code>bool</code>', '<code>true</code> or <code>false</code>'],
    ['<code>int</code>, <code>float64</code>', 'number'],
    ['<code>string</code>', 'string in double quotes'],
    ['<code>[]T</code>, arrays', 'array, a nil slice is <code>null</code> in v1'],
    ['<code>map[string]T</code>, structs', 'object'],
    ['<code>nil</code> pointer or interface', '<code>null</code>'],
    ['<code>time.Time</code>', 'string in RFC 3339 form']])}
<h3>Only seven kinds of thing</h3>
<p>JSON knows text, numbers, true, false, null, lists and objects. That is all. No date, no amount of money, no difference between whole numbers and decimals. Everything else has to be turned into one of these. A <code>time.Time</code> becomes a text. Pictures become a long text of letters. It is little, and precisely this is why everybody understands it.</p>
<h3>JSON inside JSON</h3>
<p>Real answers are nested. A customer has an address, an order has items. In Go this is a struct in a struct, and a slice of structs. <code>Order</code> has the field <code>Items []Item</code>. The package goes down by itself, as deep as necessary.</p>
<p>If you get a large, unknown answer from an API, then do not write down everything. Look for the three fields that you need, and only write structs for the way there. Whatever you do not mention is ignored. An answer from a weather service may have 200 fields. If you want to know the temperature, then your struct has two levels and one field.</p>
<p>There are tools that make structs out of an example. They are good for a beginning. But look over the result. If in the example there happened to be <code>"price": 20</code>, then they write int, and tomorrow 20.5 comes.</p>
''', kw=['JSON', 'json.Marshal', 'json.Unmarshal', 'struct tags', 'API'])

K.lesson('marshal', 'Marshal and struct tags', f'''
<h3>Filling in the form</h3>
{gorun('marshal', """
package main

import (
	"encoding/json"
	"fmt"
)

type User struct {
	Name     string   `json:"name"`
	Age      int      `json:"age,omitempty"`
	Email    string   `json:"email"`
	Password string   `json:"-"`
	Tags     []string `json:"tags,omitempty"`
}

func main() {
	u := User{Name: "Asha", Email: "asha@example.com", Password: "secret"}
	b, err := json.Marshal(u)
	fmt.Println(string(b), err)

	u.Age = 30
	u.Tags = []string{"admin"}
	pretty, _ := json.MarshalIndent(u, "", "  ")
	fmt.Println(string(pretty))
}
""", {9: 'The tag gives the JSON name.',
      10: 'omitempty: leave it out when Age is 0.',
      12: 'A dash: never put the password in JSON.',
      18: 'Marshal returns bytes and an error.',
      23: 'MarshalIndent makes it easy for people to read.'})}
<h3>Comparing the two outputs</h3>
<p>The first line is meant for machines. No spaces, no line breaks. <code>{{"name":"Asha","email":"asha@example.com"}}</code>. Look at what is missing. Age, because it is 0. Tags, because it is an empty list. And Password, because of the dash.</p>
<p>This last one is the most important sticker in the whole chapter. In 2018 Twitter asked all of its users to change their passwords, because they had ended up in readable form in an internal log file. If a field must never leave the house, put a dash on it on the day on which you create it. Even better, use a type of its own for the outside, in which the field does not exist at all. Then nobody can forget it.</p>
<p>The second output has indentations and is meant for people. Now Age is 30 and there is one tag, so both appear. For an API take the first. All these spaces cost time on the network and nobody reads them there.</p>
{note('Marshal returns <code>[]byte</code>. Convert with <code>string(b)</code> to print it. A map is written with its keys sorted, so the output is stable.', 'tip')}
<h3>The three ways of leaving something out</h3>
<p>A dash: never. <code>omitempty</code>: if it is 0, &ldquo;&rdquo;, false or an empty list. <code>omitzero</code>, since Go 1.24: if it is the zero value of its type. The difference shows with a date. An empty <code>time.Time</code> is a struct, and for omitempty a struct is never empty. So for years &ldquo;0001-01-01T00:00:00Z&rdquo; stood in countless answers, the year 1. With omitzero it is gone.</p>
<h3>Embedded and nested</h3>
<p>If you embed an Address in a Person, without a name, as in the chapter on structs, then in the JSON the fields of the address stand directly beside the name. <code>{{"name":"Asha","city":"Pune"}}</code>. If you give it a name, <code>Address Address</code> with the sticker &ldquo;address&rdquo;, then it becomes an object of its own, <code>{{"name":"Asha","address":{{"city":"Pune"}}}}</code>.</p>
<p>Both are allowed, and people mix them up. If somebody complains that a field is missing, which is nevertheless there, only one level deeper, then look for a missing or a superfluous name there. Print your struct with MarshalIndent once and put it next to the description of the other side. Two minutes, and you see each difference.</p>
<p>A test for this is quickly written. Fill in a struct, turn it into JSON, and compare it with a text that you have agreed on with the others. If somebody later renames a field in Go and forgets the sticker, then the test is red before the customers are.</p>
''', kw=['json.Marshal', 'MarshalIndent', 'omitempty', 'omitzero', 'json tag', 'exported fields'])

K.lesson('unmarshal', 'Unmarshal: JSON into Go values', f'''
<h3>The post that arrives</h3>
<p>Now somebody sends you a form. Perhaps a field is missing. Perhaps there is one on it that you have never heard of. Perhaps where the number belongs it says &ldquo;seven&rdquo;.</p>
{gorun('unmarshal', """
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"strings"
)

type Order struct {
	ID    int     `json:"id"`
	Item  string  `json:"item"`
	Price float64 `json:"price"`
}

func main() {
	var o Order
	err := json.Unmarshal([]byte(`{"id": 7, "item": "Dosa", "price": 60.5, "extra": true}`), &o)
	fmt.Printf("%+v %v\\n", o, err)

	var any1 map[string]any
	json.Unmarshal([]byte(`{"n": 5, "ok": true, "list": [1, 2]}`), &any1)
	n := any1["n"].(float64)
	fmt.Println(n+1, any1["ok"], len(any1["list"].([]any)))

	err = json.Unmarshal([]byte(`{"id": "seven"}`), &o)
	var te *json.UnmarshalTypeError
	if errors.As(err, &te) {
		fmt.Println("bad field:", te.Field, "got a JSON", te.Value)
	}

	dec := json.NewDecoder(strings.NewReader(`{"id": 1, "itme": "Idli"}`))
	dec.DisallowUnknownFields()
	var strict Order
	fmt.Println(dec.Decode(&strict))
}
""", {18: 'Pass a pointer. The unknown key extra is ignored.',
      21: 'Unknown shape: map of string to any.',
      23: 'JSON numbers become float64 inside any.',
      26: 'A string where an int is expected gives an error.',
      28: 'errors.As finds the detailed UnmarshalTypeError inside.',
      32: 'A Decoder reads from any io.Reader, such as an HTTP body.',
      33: 'Strict mode: the typo itme is reported.'})}
<h3>Four letters, one after the other</h3>
<p>The first: id 7, a dosa, 60.5, and a field <code>extra</code> that you do not know. Everything is entered, and extra is ignored. No error. This is good, because so the other side can add something new without your program breaking.</p>
<p>For it to be filled in at all you have to hand over an <code>&amp;o</code>. If you give a copy, the copy is filled in and thrown away. You know the vet with the photocopies.</p>
<p>The second: you do not know what is coming. Then take a map with <code>any</code>. And now look at the 5. It has turned into a <code>float64</code>. JSON does not say whether 5 is a whole number, so Go takes the type into which everything fits. Nearly everything. From about 9 quadrillion on a float64 can no longer hold each whole number. If somebody sends you an order number with 19 digits in this way, then the last digits come out wrong, silently. So use a struct wherever you can.</p>
<p>The third: <code>{{"id": "seven"}}</code>. Here there is an error, and with <code>errors.As</code> you get the details out of it. Field id, a string came. With this you can write a sensible answer to whoever sent it.</p>
<p>The fourth: strict. Somebody has written &ldquo;itme&rdquo; instead of &ldquo;item&rdquo;. Without the strictness the field would be ignored, the item would be empty, and somebody would get an order for nothing. With <code>DisallowUnknownFields</code> it says <code>unknown field "itme"</code>. For your own settings file this is right. For the post from outside mostly not.</p>
<h3>Reading it in does not mean it is right</h3>
<p>If a field is missing, then the zero value stands in the struct. No error. An order without a price costs 0. So after unmarshal comes the check: is there a name? Is the price above zero? JSON only looks at whether the form is legible. Whether it makes sense is your business.</p>
<h3>Missing, null or zero</h3>
<p>There are three different things that people like to mix up. The field is not there. The field is there and is null. The field is there and is 0. With <code>Age int</code> all three become 0. With <code>Age *int</code> the first two become nil and the third a pointer to 0.</p>
<p>When does this matter? When changing something. Somebody sends <code>{{"name":"Asha R."}}</code>, &ldquo;please change my name&rdquo;. Age is missing. If you now write everything into the database that is in your struct, then Asha is 0 years old. For such changes, one takes pointers, and only changes what is not nil. This method is called PATCH, and this mistake has been made in nearly every company once.</p>
<h3>Limit it</h3>
<p>The body of a request comes from outside. Somebody can send you 10 gigabytes. Put a <code>http.MaxBytesReader</code> in front of it, one megabyte for example. After that it says, &ldquo;Enough,&rdquo; and your memory stays free. It is the tap from the last chapter.</p>
''', kw=['json.Unmarshal', 'map[string]any', 'float64', 'json.Decoder', 'DisallowUnknownFields'])

K.lesson('stream', 'Streams, custom formats and json v2', f'''
<h3>Reading a newspaper that never ends</h3>
<p>A file with 5 million orders. If you read it completely and then call Unmarshal, you have it in the memory twice, once as text and once as structs. With the Decoder you read one, deal with it, and take the next.</p>
{gorun('custom', """
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strings"
)

type Rupees int

func (r Rupees) MarshalJSON() ([]byte, error) {
	return []byte(fmt.Sprintf(`"Rs %d.%02d"`, r/100, r%100)), nil
}

type Line struct {
	Item  string `json:"item"`
	Price Rupees `json:"price"`
}

func main() {
	enc := json.NewEncoder(os.Stdout)
	enc.Encode(Line{"Chai", 1550})

	dec := json.NewDecoder(strings.NewReader(`{"item":"A"} {"item":"B"} {"item":"C"}`))
	count := 0
	for dec.More() {
		var l Line
		if err := dec.Decode(&l); err != nil {
			break
		}
		count++
	}
	fmt.Println("decoded", count)
}
""", {10: 'Money kept in paise as an int avoids float rounding.',
      12: 'MarshalJSON decides how this type looks in JSON.',
      22: 'Encoder writes JSON plus a new line to any Writer.',
      25: 'A stream of three JSON values in a row.',
      27: 'More reports whether another value is waiting.'})}
<h3>Money with its own look</h3>
<p><code>Rupees</code> is a whole number of paise. 1550. On the outside it says &ldquo;Rs 15.50&rdquo;, because the type has a method <code>MarshalJSON</code>. If a type has this, then the package asks it how it would like to be written. This is the interface trick again. A notice, &ldquo;Whoever has this method may do it themselves.&rdquo;</p>
<p>Why paise and not 15.50 as a float64? Because 0.1 + 0.2 in a computer gives 0.30000000000000004. With one bill nobody notices. With a million, the cash is wrong in the evening, and nobody can find out why. Money is counted in the smallest coin.</p>
<p>Then three objects come one after the other, and the Decoder counts them. <code>decoded 3</code>. At no time was more than one in its hands.</p>
{gorun('v2', """
package main

import (
	jsonv1 "encoding/json"
	"encoding/json/v2"
	"fmt"
)

type P struct {
	Name string         `json:"name"`
	Tags []string       `json:"tags"`
	M    map[string]int `json:"m"`
}

func main() {
	b1, _ := jsonv1.Marshal(P{Name: "a"})
	b2, _ := json.Marshal(P{Name: "a"})
	fmt.Println("v1:", string(b1))
	fmt.Println("v2:", string(b2))

	var x, y P
	json.Unmarshal([]byte(`{"NAME":"z"}`), &x)
	jsonv1.Unmarshal([]byte(`{"NAME":"z"}`), &y)
	fmt.Printf("v2 %q, v1 %q\\n", x.Name, y.Name)

	var z P
	fmt.Println(json.Unmarshal([]byte(`{"name":"a","name":"b"}`), &z))
}
""", {5: 'The new package of Go 1.27.',
      18: 'v1 writes null for nil slices and maps.',
      19: 'v2 writes [] and {} instead.',
      24: 'v2 matches names with exact case. v1 ignores case.',
      27: 'v2 rejects duplicate names, a known security trap.'}, title='encoding/json v1 versus v2 (real Go 1.27)')}
<h3>The new version</h3>
<p>Since Go 1.27 there is a second edition of the package. The first is from 2011, and some things in it one would do differently today. One cannot change them, as millions of programs rely on them. So there is a new one beside it.</p>
<p>A nil slice was <code>null</code> in the old one and is <code>[]</code> in the new one. JavaScript programmers all over the world will be relieved, since their <code>for</code> over null has crashed often enough. Names must match exactly. The old one accepted NAME for name, the new one does not.</p>
<p>And the last line: a name that occurs twice is an error. This sounds pedantic. But imagine that one program checks the first &ldquo;amount&rdquo; and a second program pays out the second. Attacks have been built from this.</p>
{versus('encoding/json (v1)', ['Since Go 1.0, used everywhere', 'nil slice is null', 'Names match ignoring case', 'Duplicate names: last one wins'],
        'encoding/json/v2', ['Standard in Go 1.27', 'nil slice is []', 'Names match exactly', 'Duplicate names are an error, and it is faster'])}
<h3>Which one should you take</h3>
<p>In a new program v2. In an old one, only if you have a test for everything that goes out, since <code>null</code> and <code>[]</code> are different for whoever reads it. There is no hurry. The old one will still be there in twenty years.</p>
<h3>One line per thing</h3>
<p>For log files and for large exports one form has become common: one complete JSON object per line, without a list around it. It is called JSON Lines. The Encoder writes precisely this, since it ends each object with a line break.</p>
<p>The advantage over one huge list: if at line 3 million something is broken, then you still have the 2,999,999 before it. With a list the whole file is unreadable as soon as the last bracket is missing. And one can cut it up, append to it, and count it with a simple tool. If you ever have the choice of how a large amount is to be delivered, then take this one.</p>
''', kw=['json.Encoder', 'json.Decoder', 'MarshalJSON', 'encoding/json/v2', 'stream', 'Go 1.27'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Marshal a struct, Unmarshal into a struct, use json tags.</p>',
        '<p>omitempty, omitzero, the dash tag, map of any, Decoder over an HTTP body.</p>',
        '<p>Custom MarshalJSON, RawMessage for delayed decoding, strict decoding, json v2 options.</p>',
        '<p>Streaming gigabytes with Decoder tokens, choosing v2 for speed and safety, versioning API payloads.</p>')}
{grow('Turn structs into JSON.', 'Decode real API replies.', 'Design safe, fast payloads.')}
<h3>Working one out by hand</h3>
<p>Here is a struct: Title &ldquo;Go&rdquo;, Pages 0 with <code>json:"pages,omitempty"</code>, ISBN &ldquo;123&rdquo; with <code>json:"isbn"</code>, notes &ldquo;private&rdquo; with a small n, and Tags, nil, with no sticker. What comes out with the old package?</p>
<p>Title has no sticker, so &ldquo;Title&rdquo;:&ldquo;Go&rdquo;. Pages is 0, left out. &ldquo;isbn&rdquo;:&ldquo;123&rdquo;. notes is invisible. Tags is nil, so &ldquo;Tags&rdquo;:null. Together <code>{{"Title":"Go","isbn":"123","Tags":null}}</code>. If you got this without looking anything up, then you can read any Go API. And if your colleague asks why their web page crashes with &ldquo;Cannot read properties of null&rdquo;, you already know which line to look at.</p>
<h3>A second example: the seed exchange between Oaxaca and Sapporo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Citlali Ramírez in Oaxaca collects maize. Kenji Watanabe in Sapporo does too. For years they have been sending each other seeds and with them letters. Each of the two has a system of their own at home. Citlali has drawers with colours. Kenji has a notebook in which everything is sorted by altitude. When they began, Kenji wrote, &ldquo;From the third page, at the bottom.&rdquo; Citlali wrote, &ldquo;From the drawer that sticks.&rdquo;</p>
<p>They agree on a card. Name, altitude, colour, number of grains. On the inside, at home, each one keeps doing it their own way. Only when something goes into the envelope does somebody fill in the card.</p>
<p>In Citlali&rsquo;s notes beside each variety there is also the name of the farmer who gave it to her and what she paid. &ldquo;This does not go on the card,&rdquo; she says to her nephew, who helps with it. He nods. Next month it is on it. He had copied everything out. She pastes a strip of paper over these two lines in her book. Whoever copies now cannot see it.</p>
<p>One card arrives in Sapporo without an altitude. Kenji writes 0. He plants the maize in the garden by the sea. It comes from 2,400 metres and does not survive June. &ldquo;Why did you write zero?&rdquo; &ldquo;There was nothing there.&rdquo; &ldquo;Nothing is not zero,&rdquo; writes Citlali. Since then there has been a small box to tick, &ldquo;not known&rdquo;.</p>
<p>Then a card has a new field, &ldquo;goes well with beans&rdquo;. Kenji has no place for it, shrugs, and enters the rest. This is fine. A different card says &ldquo;colur: blue&rdquo;. He sees no colour on it and enters none. A year later he finds out that he has been looking for blue maize for eleven months that was in his own cupboard. Now he compares every heading with his list, and if one is not on it, he asks.</p>
<p>One day a crate arrives with 3,000 cards. His daughter wants to spread all of them out in the living room in order to get an overview. &ldquo;One card,&rdquo; says Kenji. &ldquo;Enter it. Put it away. The next card.&rdquo;</p>
<p>And there was the card on which the number of grains stood twice. Above it said 50, below it 500. The customs officer read the upper one, and Kenji&rsquo;s daughter the lower. They have a new rule: if something is on it twice, the card goes back. &ldquo;I do not want to guess which one was meant,&rdquo; says Kenji. &ldquo;Somebody might have meant me to guess.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;If Unmarshal does not report an error, then the data is fine.&rdquo; It only means that the text was proper JSON and that the types fitted. <code>{{}}</code> is proper JSON. You get a struct full of zeros and no error. Half of all strange orders, with price 0 and an empty name, come about like this. Reading and checking are two steps. Write a method <code>Validate() error</code> for each type that comes from outside, and call it in the line right after.</p>
{task('total', 'm', 'Total of an order', '<p>Decode the JSON into the <code>Order</code> struct and print the total price of all lines as <code>total: 95</code>.</p>', """
package main

import (
	"encoding/json"
	"fmt"
)

type Line struct {
	Item  string
	Price int
	Qty   int
}

type Order struct {
	Lines []Line
}

func main() {
	data := `{"lines":[{"item":"tea","price":15,"qty":3},{"item":"cake","price":50,"qty":1}]}`
	var o Order
	_ = data
	_ = json.Unmarshal
	fmt.Println("total:", len(o.Lines))
}
""", """
package main

import (
	"encoding/json"
	"fmt"
)

type Line struct {
	Item  string
	Price int
	Qty   int
}

type Order struct {
	Lines []Line
}

func main() {
	data := `{"lines":[{"item":"tea","price":15,"qty":3},{"item":"cake","price":50,"qty":1}]}`
	var o Order
	if err := json.Unmarshal([]byte(data), &o); err != nil {
		fmt.Println(err)
		return
	}
	total := 0
	for _, l := range o.Lines {
		total += l.Price * l.Qty
	}
	fmt.Println("total:", total)
}
""", 'total: 95\n', 'v1 matches lines to Lines ignoring case, so no tags are needed here. Multiply price by qty.')}
''', kw=['beginner', 'expert', 'order total'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take an object from your desk and write it as JSON, a book for instance. Which fields are text, which are numbers, what is a list? Is there something in it that JSON does not know at all, a date perhaps? How do you write it?</p>
<p>Then say what happens to these three: a field without a sticker, one with a dash, one with a small first letter. Under its own name. Never. Never. And which of the last two is the safer? Both do it, but the dash tells the reader that it was on purpose.</p>
{recap([
    '<b>Marshal</b> turns exported fields into JSON. Tags rename, omitempty and omitzero skip, a dash hides.',
    '<b>Unmarshal</b> needs a pointer. Missing keys stay zero, extra keys are ignored unless you disallow them.',
    '<b>any</b> holds numbers as float64, objects as map[string]any, arrays as []any.',
    '<b>Encoder and Decoder</b> stream JSON through any Writer and Reader.',
    '<b>json/v2</b> in Go 1.27: [] for nil slices, exact names, duplicate names rejected.'],
    'Standard library 1.3: time.')}
''', kw=['summary'])

K.quiz('e', 'Which function turns a struct into JSON?', ['json.Unmarshal', 'json.Marshal', 'json.Parse', 'fmt.JSON'], 1, 'Marshal.', 'It returns []byte and error.')
K.quiz('e', 'Which fields appear in JSON?', ['All fields', 'Exported fields (capital letter)', 'Only tagged fields', 'Only strings'], 1, 'Exported.', 'Lower case fields are skipped.')
K.quiz('e', 'What does the tag <code>json:"-"</code> do?', ['Renames to dash', 'Hides the field', 'Makes it optional', 'Nothing'], 1, 'Hide.', 'Good for passwords.')
K.quiz('e', 'What must you pass to Unmarshal?', ['A value', 'A pointer', 'A string', 'A channel'], 1, 'Pointer.', 'It needs to write into it.')
K.quiz('m', 'A JSON number decoded into any has which Go type?', ['int', 'float64', 'string', 'json.Number'], 1, 'One number type.', 'Unless you use UseNumber.')
K.quiz('m', 'What does omitempty skip?', ['Nothing', 'Empty values like 0, "", nil, empty slices', 'Only nil', 'Only strings'], 1, 'Empty.', 'omitzero (Go 1.24) skips only zero values.')
K.quiz('m', 'How does v1 write a nil slice?', ['[]', 'null', '""', 'It panics'], 1, 'null.', 'v2 writes [].')
K.quiz('m', 'Which method gives a type its own JSON form?', ['String()', 'MarshalJSON()', 'Format()', 'Encode()'], 1, 'Marshaler.', 'UnmarshalJSON for the reverse.')
K.quiz('h', 'How do you catch a typo like "itme" in a config file?', ['omitempty', 'Decoder.DisallowUnknownFields()', 'MarshalIndent', 'A dash tag'], 1, 'Strict.', 'Unknown keys become errors.')
K.quiz('h', 'v2 and the JSON {"name":"a","name":"b"}?', ['Takes a', 'Takes b', 'Returns a duplicate name error', 'Merges them'], 2, 'Strict.', 'Duplicates can be used to trick parsers.')
K.quiz('x', 'Interview: why keep money as an int number of paise rather than float64 in JSON?', ['Shorter JSON', 'Floats cannot hold most decimal fractions exactly, so sums drift', 'Faster parsing only', 'JSON has no floats'], 1, 'Exactness.', '0.1 + 0.2 is not exactly 0.3 in floating point.')

K.calc('e', 'An order has tea 15 x 3 and cake 50 x 1. Total?', '95', 'Price times qty.', ['15 &times; 3 = 45.', '50 &times; 1 = 50.', eq('45 + 50 = 95')], check=95)
K.calc('e', 'A User has 6 fields: 4 exported, one tagged "-", one lower case. How many can ever appear in JSON?', '3', 'Exported and not hidden.', ['4 exported.', 'One of them is hidden by the dash.', eq('4 &minus; 1 = 3')], check=3)
K.calc('m', 'Rupees(1550) with the MarshalJSON above prints Rs 15.50. What is r/100 for r = 1550?', '15', 'Integer division.', ['1550 / 100 = 15 remainder 50.', 'r%100 = 50.', eq('15')], check=15)
K.calc('m', 'How many bytes is the JSON <code>{"id":7}</code>?', '8', 'Count characters.', ['{ and } are 2.', '"id" is 4, : is 1.', '7 is 1.', eq('2 + 4 + 1 + 1 = 8')], check=8)
K.calc('h', 'A stream has 3 JSON values. How many times does dec.More() return true?', '3', 'Once per value.', ['True before A, B and C.', 'False after C.', eq('3')], check=3)
K.calc('h', 'An API returns 2,000 orders per second, each 600 bytes. Megabytes per minute (1 MB = 1,000,000 bytes)?', '72', 'Rate times size times 60.', ['2,000 &times; 600 = 1,200,000 bytes a second.', '&times; 60 = 72,000,000.', eq('72 MB a minute')], check=72)

K.must('Marshal', 'json.Marshal(v) ([]byte, error). MarshalIndent for humans. Only exported fields.')
K.must('Tags', '`json:"name"`, `json:"name,omitempty"`, `json:"when,omitzero"` (Go 1.24), `json:"-"`.')
K.must('Unmarshal', 'json.Unmarshal(data, &v). Missing keys stay zero. any gives float64, map[string]any, []any.')
K.must('Streams', 'json.NewDecoder(r).Decode(&v), dec.More(), DisallowUnknownFields. json.NewEncoder(w).Encode(v).')
K.must('Custom and v2', 'MarshalJSON and UnmarshalJSON methods. encoding/json/v2 (Go 1.27): [] for nil, exact names, no duplicates.')

T = K.topic(
    slug='go-json', topic='go-json', step=(1, 'Text, files and data', 'go-s1', 'Printing, files, JSON and time.', 'Intermediate'),
    title='JSON with encoding/json', short='JSON', badge='1.2', minutes=45,
    lead='Turn Go structs into JSON and back, control names with struct tags, decode unknown shapes, stream large data, write custom formats, and meet encoding/json/v2 from Go 1.27.',
    desc='Go encoding/json Marshal Unmarshal MarshalIndent, struct tags omitempty omitzero dash, map[string]any float64, json.Decoder DisallowUnknownFields, json.Encoder, MarshalJSON, encoding/json/v2 Go 1.27 differences',
    summary='JSON in Go: tags, Marshal, Unmarshal, streams, custom types and json/v2.',
    keywords=['JSON', 'Marshal', 'Unmarshal', 'struct tags', 'json/v2'],
    recap='<p>Struct tags name the fields, Marshal and Unmarshal convert, Decoder and Encoder stream, and json/v2 is stricter and faster.</p>',
    added='2026-12-03')
