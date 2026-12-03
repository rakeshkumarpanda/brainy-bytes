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
{talk('When a weather app on your phone asks a server for the forecast, the answer usually comes back as JSON: plain text with names and values, like a name in quotes, a colon, then a value. Almost every web API, config file and log system speaks JSON. Go turns a struct into JSON with json dot Marshal and turns JSON back into a struct with json dot Unmarshal. Small labels called struct tags say what each field is called in the JSON.')}
{viz('gojson')}
{table(['Go type', 'JSON'], [
    ['<code>bool</code>', '<code>true</code> or <code>false</code>'],
    ['<code>int</code>, <code>float64</code>', 'number'],
    ['<code>string</code>', 'string in double quotes'],
    ['<code>[]T</code>, arrays', 'array, a nil slice is <code>null</code> in v1'],
    ['<code>map[string]T</code>, structs', 'object'],
    ['<code>nil</code> pointer or interface', '<code>null</code>'],
    ['<code>time.Time</code>', 'string in RFC 3339 form']])}
''', kw=['JSON', 'json.Marshal', 'json.Unmarshal', 'struct tags', 'API'])

K.lesson('marshal', 'Marshal and struct tags', f'''
{talk('Only exported fields, the ones that start with a capital letter, appear in the JSON. A tag like json colon quote name quote renames the field. Adding omitempty skips the field when it is empty, such as zero, an empty string or a nil slice. A dash hides the field completely, which is how you keep a password out of an API reply. Go 1.24 added omitzero, which skips a value only when it is the zero value of its type, and works well for time dot Time.')}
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
{note('Marshal returns <code>[]byte</code>. Convert with <code>string(b)</code> to print it. A map is written with its keys sorted, so the output is stable.', 'tip')}
''', kw=['json.Marshal', 'MarshalIndent', 'omitempty', 'omitzero', 'json tag', 'exported fields'])

K.lesson('unmarshal', 'Unmarshal: JSON into Go values', f'''
{talk('Unmarshal reads JSON bytes into a pointer to your value. Fields that are missing in the JSON keep their zero values, and extra keys in the JSON are ignored. When you do not know the shape, decode into a map of string to any. Be careful: every JSON number then becomes a float64, even 5, because JSON has only one number type. For strict APIs, a Decoder with DisallowUnknownFields refuses keys you did not expect, which catches typing mistakes in config files.')}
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
''', kw=['json.Unmarshal', 'map[string]any', 'float64', 'json.Decoder', 'DisallowUnknownFields'])

K.lesson('stream', 'Streams, custom formats and json v2', f'''
{talk('For an HTTP request body or a huge file you do not read everything first. json dot NewDecoder reads values one after another from any Reader, and json dot NewEncoder writes them to any Writer, one per line. A type can also decide its own JSON look by having MarshalJSON and UnmarshalJSON methods. Finally, Go 1.27 ships encoding slash json slash v2, a faster and stricter version. It writes an empty list instead of null for a nil slice, matches names with exact case, and rejects duplicate names.')}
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
{versus('encoding/json (v1)', ['Since Go 1.0, used everywhere', 'nil slice is null', 'Names match ignoring case', 'Duplicate names: last one wins'],
        'encoding/json/v2', ['Standard in Go 1.27', 'nil slice is []', 'Names match exactly', 'Duplicate names are an error, and it is faster'])}
''', kw=['json.Encoder', 'json.Decoder', 'MarshalJSON', 'encoding/json/v2', 'stream', 'Go 1.27'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Marshal a struct, Unmarshal into a struct, use json tags.</p>',
        '<p>omitempty, omitzero, the dash tag, map of any, Decoder over an HTTP body.</p>',
        '<p>Custom MarshalJSON, RawMessage for delayed decoding, strict decoding, json v2 options.</p>',
        '<p>Streaming gigabytes with Decoder tokens, choosing v2 for speed and safety, versioning API payloads.</p>')}
{grow('Turn structs into JSON.', 'Decode real API replies.', 'Design safe, fast payloads.')}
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
