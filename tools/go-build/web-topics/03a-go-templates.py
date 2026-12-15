# Building real systems 1.4: templates and go:embed. Checked against the text/template and html/template package docs
# (actions, pipelines, range with else, define, block, template, FuncMap, Must, Option missingkey=error, contextual
# autoescaping in HTML, attribute, URL and JavaScript contexts), the Go 1.24 release notes (range over integers and
# functions in templates), the embed package docs (go:embed on string, []byte and embed.FS, patterns, hidden files and
# the all: prefix, Go 1.16) and the net/http docs (FileServerFS, Go 1.22). Every program is a real run with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh, see

chapter('go-templates')
K = Kit()

K.lesson('text', 'Templates with text/template', f'''
{talk('A template is a letter with blanks, like a wedding card where only the names change. You write the text once, mark the blanks with double curly braces, and Go fills them from your data. A dot means the current data. You can loop with range, choose with if, and pass values through functions with a pipe sign, the way water flows through pipes. Go uses templates for web pages, emails, config files and even code generation. Kubernetes Helm charts and the docker command line format flag use this same template language.')}
{gorun('bill', """
package main

import (
	"os"
	"strings"
	"text/template"
)

type Item struct {
	Name  string
	Qty   int
	Price float64
}

type Bill struct {
	Shop  string
	Items []Item
	Paid  bool
}

const bill = `{{.Shop | upper}}
{{range $i, $it := .Items}}{{add $i 1}}. {{printf "%-8s" $it.Name}} x{{$it.Qty}}  ₹{{printf "%.2f" (total $it)}}
{{else}}No items.
{{end}}{{if .Paid}}Paid, thank you!{{else}}Please pay at the counter.{{end}}
{{range 3}}*{{end}}
`

func main() {
	funcs := template.FuncMap{
		"upper": strings.ToUpper,
		"add":   func(a, b int) int { return a + b },
		"total": func(it Item) float64 { return float64(it.Qty) * it.Price },
	}
	t := template.Must(template.New("bill").Funcs(funcs).Parse(bill))

	t.Execute(os.Stdout, Bill{Shop: "Sharma Sweets", Items: []Item{{"Ladoo", 4, 15}, {"Samosa", 2, 12.5}}, Paid: true})
	t.Execute(os.Stdout, Bill{Shop: "Empty Cart"})
}
""", {21: 'A pipeline: the value flows into the upper function.', 22: 'range loops over the slice. {{else}} runs when it is empty.', 24: 'if and else pick text by a condition.', 25: 'Since Go 1.24, range also works over a number.', 29: 'FuncMap adds your own functions to templates.', 34: 'Must panics on a parse error, so a broken template stops the program at start up.', 36: 'Execute fills the template with data and writes the result.'}, title='A shop bill from one template')}
{table(['Action', 'What it does'], [
    ['<code>{{.Name}}</code>', 'Print a field of the current data'],
    ['<code>{{if .Paid}} ... {{else}} ... {{end}}</code>', 'Choose text by a condition'],
    ['<code>{{range .Items}} ... {{else}} ... {{end}}</code>', 'Loop, with text for an empty list'],
    ['<code>{{with .Address}} ... {{end}}</code>', 'Change the dot to a value, skip if empty'],
    ['<code>{{.Name | upper}}</code>', 'Pipe a value into a function'],
    ['<code>{{- .Name -}}</code>', 'Trim the spaces and new lines around an action']])}
''', kw=['text/template', 'template actions', 'pipeline', 'range', 'if else', 'FuncMap', 'template.Must', 'Execute', 'Helm'])

K.lesson('errors', 'When templates go wrong', f'''
{talk('Templates are checked in two moments. Parse checks the shape, so a missing brace fails at once. But a misspelled field name is only found when the template runs with real data. And by then, part of the page may already be written to the user. Three habits help: parse every template at start up with Must so a broken file stops the program before it serves anyone, render into a buffer first and only send it if there was no error, and use the missingkey equals error option so a missing map key fails loudly instead of printing no value.')}
{gorun('errors', """
package main

import (
	"fmt"
	"os"
	"text/template"
)

type User struct{ Name string }

func main() {
	_, err := template.New("bad").Parse("Hello {{.Name}")
	fmt.Println("parse error:", err)

	t := template.Must(template.New("t").Parse("Hi {{.Nmae}}\\n"))
	err = t.Execute(os.Stdout, User{Name: "Asha"})
	fmt.Println("exec error:", err)

	m := template.Must(template.New("m").Parse("City: {{.city}}\\n"))
	m.Execute(os.Stdout, map[string]string{})
	strict := template.Must(template.New("m").Option("missingkey=error").Parse("City: {{.city}}\\n"))
	err = strict.Execute(os.Stdout, map[string]string{})
	fmt.Println("\\nstrict error:", err)
}
""", {12: 'A missing brace is a parse error.', 15: 'A typo in a field name is only found when the template runs.', 16: 'Execute already wrote "Hi " before it failed.', 19: 'A missing map key prints <no value> by default.', 21: 'missingkey=error turns a missing key into an error instead.'}, title='Parse errors, run time errors and missing keys')}
{steps('Safe rendering habits', ['Parse all templates once at start up with template.Must.', 'Execute into a bytes.Buffer, then write it to the response only if err is nil.', 'Use Option("missingkey=error") for maps.', 'Test every template with sample data in a unit test.'])}
''', kw=['parse error', 'execute error', 'missingkey=error', 'bytes.Buffer', 'template testing', '<no value>'])

K.lesson('html', 'Safe web pages with html/template', f'''
{talk('For web pages, always use html slash template. It has the same language as text slash template, but it understands HTML. It works out whether each blank sits in normal text, inside an attribute, inside a link, or inside a script, and escapes the value the right way for that place. So a review that contains a script tag is shown as text instead of running in every visitor\'s browser. This protection is called contextual autoescaping. Layouts are built from named pieces with define, block and template, like a newspaper page with fixed header and footer and a changing story in the middle.')}
{viz('gohtmlesc')}
{gorun('layout', """
package main

import (
	"html/template"
	"os"
)

const layout = `{{define "page"}}<html><title>{{block "title" .}}Shop{{end}}</title>
<body>{{template "content" .}}</body></html>
{{end}}`

const product = `{{define "title"}}{{.Name}} | Shop{{end}}
{{define "content"}}<h1>{{.Name}}</h1>
<p>{{.Review}}</p>
<a href="/search?q={{.Name}}" title="{{.Review}}">More like this</a>
<script>var name = {{.Name}};</script>{{end}}`

func main() {
	t := template.Must(template.New("site").Parse(layout))
	template.Must(t.Parse(product))

	data := map[string]string{
		"Name":   `Tea & "Biscuits"`,
		"Review": `<script>steal(document.cookie)</script> tasty!`,
	}
	t.ExecuteTemplate(os.Stdout, "page", data)
}
""", {8: 'block defines a default that other files can replace.', 9: 'template includes another named template.', 12: 'The product file overrides the title block.', 14: 'In HTML text, the script tag is escaped.', 15: 'In a URL, the same value is percent encoded.', 16: 'In JavaScript, it becomes a safe quoted string.', 26: 'ExecuteTemplate runs one named template.'}, title='A layout with blocks and automatic escaping')}
{note('Never turn escaping off by wrapping user input in <code>template.HTML</code>. That type tells html/template the text is already safe, so any script inside it runs. Use it only for HTML your own code produced.', 'warn')}
{see('golang', 'go-security', 'Cross site scripting', 'The security chapter shows the same attack against text/template.')}
''', kw=['html/template', 'contextual autoescaping', 'XSS', 'define', 'block', 'template', 'layout', 'ExecuteTemplate', 'template.HTML'])

K.lesson('embed', 'Ship files inside the binary with go:embed', f'''
{talk('A Go program builds into one file, which is easy to copy to a server. But a web app also needs templates, CSS, images and maybe a version file. Since Go 1.16, a go colon embed comment puts those files inside the binary at build time, like packing your tiffin into the school bag instead of carrying it separately. A string or byte slice variable gets one file. An embed dot FS variable gets a whole folder, and it works with ParseFS, FileServerFS and every io slash fs function. Below, the second command moves the files away and runs the built program, and it still works.')}
{gomodule('shop', {'go.mod': 'module example.com/shop\n\ngo 1.27\n', 'version.txt': '1.4.2\n', 'templates/home.tmpl': """
<h1>{{.Shop}}</h1>
<ul>{{range .Items}}<li>{{.}}</li>{{end}}</ul>
<footer>version {{.Version}}</footer>
""", 'static/style.css': """
h1 { color: teal; }
""", 'main.go': """
package main

import (
	"embed"
	"fmt"
	"html/template"
	"io/fs"
	"net/http"
	"net/http/httptest"
	"strings"
)

//go:embed version.txt
var version string

//go:embed templates/*.tmpl
var templateFiles embed.FS

//go:embed static
var staticFiles embed.FS

var pages = template.Must(template.ParseFS(templateFiles, "templates/*.tmpl"))

func main() {
	fmt.Println("version:", strings.TrimSpace(version))
	fs.WalkDir(staticFiles, ".", func(path string, d fs.DirEntry, err error) error {
		fmt.Println("embedded:", path)
		return nil
	})

	mux := http.NewServeMux()
	mux.Handle("GET /static/", http.FileServerFS(staticFiles))
	mux.HandleFunc("GET /{$}", func(w http.ResponseWriter, r *http.Request) {
		pages.ExecuteTemplate(w, "home.tmpl", map[string]any{
			"Shop": "Sharma Sweets", "Items": []string{"Ladoo", "Jalebi"}, "Version": strings.TrimSpace(version),
		})
	})

	for _, path := range []string{"/", "/static/style.css", "/static/missing.css"} {
		rec := httptest.NewRecorder()
		mux.ServeHTTP(rec, httptest.NewRequest("GET", path, nil))
		fmt.Printf("\\nGET %s -> %d %s\\n%s", path, rec.Code, rec.Header().Get("Content-Type"), rec.Body.String())
	}
}
"""}, cmd=(('go', 'run', '.'), ('sh', '-c', 'go build -o shop . && mkdir gone && mv templates static version.txt gone/ && ./shop | head -2')), notes={'main.go': {13: 'A go:embed comment right above a package level variable.', 14: 'A string variable gets the file as text.', 16: 'Patterns can match many files.', 17: 'embed.FS is a read only file system inside the binary.', 22: 'ParseFS reads templates straight from the embedded files.', 26: 'embed.FS works with every io/fs function.', 32: 'FileServerFS (Go 1.22) serves the embedded files over HTTP.', 40: 'httptest lets us call the server without a network.'}}, title='A shop page with embedded templates and CSS')}
{table(['Rule', 'Why'], [
    ['The comment goes right above a package level <code>var</code>', 'Embedding happens at build time, not inside functions'],
    ['Import <code>embed</code>, even as <code>_ "embed"</code> for string and []byte', 'The compiler needs the package'],
    ['Paths are relative to the package folder, and cannot use <code>..</code>', 'A package can only embed its own files'],
    ['Files starting with . or _ are skipped unless you write <code>all:</code>', 'So .git and editor files are not shipped by accident'],
    ['Embedded files are read only', 'They are part of the program']])}
''', kw=['go:embed', 'embed.FS', 'embed string', 'ParseFS', 'FileServerFS', 'single binary', 'static files', 'all: prefix', 'io/fs'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Fill a text/template with a struct. Use if and range.</p>',
        '<p>FuncMap, Must, render into a buffer, missingkey=error.</p>',
        '<p>html/template layouts with define and block, contextual escaping, embedding templates and static files.</p>',
        '<p>Template caches per page, hot reload in development with os.DirFS and embed in production, code generation with go generate and text/template.</p>')}
{grow('Fill blanks.', 'Build safe pages.', 'Ship one binary.')}
{task('greet', 'e', 'A greeting card', '<p>Write a template that prints <code>Happy Diwali, Meera!</code> then <code>From: Ravi, Asha</code> using the fields of <code>Card</code>. Use range with a comma between names.</p>', """
package main

import (
	"os"
	"text/template"
)

type Card struct {
	Festival string
	To       string
	From     []string
}

func main() {
	const card = `TODO`
	t := template.Must(template.New("card").Parse(card))
	t.Execute(os.Stdout, Card{"Diwali", "Meera", []string{"Ravi", "Asha"}})
}
""", """
package main

import (
	"os"
	"text/template"
)

type Card struct {
	Festival string
	To       string
	From     []string
}

func main() {
	const card = `Happy {{.Festival}}, {{.To}}!
From: {{range $i, $n := .From}}{{if $i}}, {{end}}{{$n}}{{end}}
`
	t := template.Must(template.New("card").Parse(card))
	t.Execute(os.Stdout, Card{"Diwali", "Meera", []string{"Ravi", "Asha"}})
}
""", 'Happy Diwali, Meera!\nFrom: Ravi, Asha\n', 'Index 0 is false in if, so the comma is written only before the second name onwards.')}
''', kw=['beginner', 'expert', 'greeting template'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>text/template</b>: {{.Field}}, if, range with else, with, pipes, FuncMap. Range over numbers since Go 1.24.',
    '<b>Errors</b>: Must at start up, render into a buffer, missingkey=error.',
    '<b>html/template</b>: the same language with contextual escaping. Layouts with define, block and template.',
    '<b>go:embed</b>: string, []byte or embed.FS, filled at build time. ParseFS and FileServerFS read it.',
    '<b>One binary</b>: templates, CSS and images travel inside the program.'],
    'Building real systems 2.1: gRPC and protobuf.')}
''', kw=['summary'])

K.quiz('e', 'What does {{.Name}} print?', ['The word Name', 'The Name field of the current data', 'A variable called dot', 'Nothing'], 1, 'Dot is the data.', 'Fields are read from the value passed to Execute.')
K.quiz('e', 'Which package should render web pages?', ['text/template', 'html/template', 'fmt', 'strings'], 1, 'html/template.', 'It escapes by context.')
K.quiz('e', 'Which comment puts a file inside the binary?', ['//go:generate', '//go:embed', '//go:build', '// embed:'], 1, 'go:embed.', 'Since Go 1.16.')
K.quiz('m', 'What does {{else}} inside range do?', ['Runs for every item', 'Runs when the list is empty', 'Breaks the loop', 'Not allowed'], 1, 'Empty case.', 'Like an empty cart message.')
K.quiz('m', 'Why use template.Must at start up?', ['Speed', 'A broken template stops the program before it serves anyone', 'It escapes HTML', 'It caches files'], 1, 'Fail fast.', 'Must panics on a parse error.')
K.quiz('m', 'A map key is missing. What does a default template print?', ['An error', '<no value>', 'nil', 'Nothing at all'], 1, 'Default.', 'Option("missingkey=error") makes it fail.')
K.quiz('m', 'Which variable type holds a whole embedded folder?', ['string', '[]byte', 'embed.FS', 'os.File'], 2, 'A file system.', 'It works with io/fs.')
K.quiz('h', 'html/template meets a value inside href="/s?q={{.}}". What happens?', ['HTML entities only', 'It is percent encoded for a URL', 'Nothing', 'It is removed'], 1, 'Context.', 'Each place gets its own escaping.')
K.quiz('h', 'Which files does //go:embed static skip?', ['None', 'Files starting with . or _', 'CSS files', 'Large files'], 1, 'Hidden files.', 'Write all:static to include them.')
K.quiz('h', 'Why render into a bytes.Buffer first?', ['Speed', 'So a failed template does not send half a page', 'html/template needs it', 'Buffers escape HTML'], 1, 'All or nothing.', 'Then send a clean error page instead.')
K.quiz('x', 'Interview: how do you get hot reload of templates in development but one binary in production?', ['Not possible', 'Use os.DirFS in development and embed.FS in production behind the same fs.FS', 'Copy files by hand', 'Use text/template'], 1, 'Both are fs.FS.', 'Pick one with a flag or build tag.')

K.calc('e', 'A bill has items 4 ladoo at 15 and 2 samosa at 12.5. Total in rupees?', '85', 'Add both lines.', ['4 &times; 15 = 60.', '2 &times; 12.5 = 25.', eq('60 + 25 = 85')], check=85)
K.calc('e', '{{range 3}}*{{end}} prints how many stars?', '3', 'Range over a number.', ['range 3 gives 0, 1 and 2.', 'One star each time.', eq('3 stars')], check=3)
K.calc('m', 'A page has 5 places with {{.Name}}. html/template escapes how many times per render?', '5', 'Each place.', ['Every action is escaped where it appears.', 'Five actions.', eq('5')], check=5)
K.calc('m', 'Embedding 3 templates of 4 KB and a 20 KB CSS file adds about how many KB to the binary?', '32', 'Add sizes.', ['3 &times; 4 = 12 KB.', 'Plus 20 KB of CSS.', eq('12 + 20 = 32 KB')], check=32)
K.calc('h', 'Parsing a template takes 2 ms. A page gets 500 requests a second. CPU ms per second saved by parsing once at start up?', '1000', 'Parse cost times requests.', ['Parsing per request: 500 &times; 2 ms.', 'Parsing once: almost nothing per request.', eq('1000 ms saved each second')], check=1000)
K.calc('h', 'html/template turns each less than sign into a 4 character entity. A review has 40 other characters and 6 less than signs. Length after escaping?', '64', 'Each sign grows to 4 characters.', ['The 40 other characters stay as they are.', '6 signs become 6 &times; 4 = 24 characters.', eq('40 + 24 = 64')], check=64)

K.must('Actions', '{{.F}}, {{if}} {{else}} {{end}}, {{range}} {{else}} {{end}}, {{with}}, {{. | fn}}, {{- trim -}}.')
K.must('Setup', 'template.Must(template.New("x").Funcs(fm).Parse(s)), Option("missingkey=error"), Execute into a buffer.')
K.must('HTML', 'html/template escapes by context. define, block, template, ExecuteTemplate. Never wrap user input in template.HTML.')
K.must('Embed', '//go:embed file (string, []byte) or dir (embed.FS). all: includes hidden files. No .. paths.')
K.must('Serve', 'template.ParseFS(fsys, "templates/*.tmpl"), http.FileServerFS(fsys) (Go 1.22).')

T = K.topic(
    slug='go-templates', topic='go-templates', step=(1, 'Web services', 'go-w1', 'HTTP servers, REST APIs and databases.', 'Intermediate'),
    title='Templates and go:embed', short='Templates and embed', badge='1.4', minutes=45,
    lead='Fill text and web pages from data with text/template and html/template, keep pages safe with contextual escaping, catch template errors early, and pack templates, CSS and files into one binary with go:embed.',
    desc='Go templates: text/template actions, pipelines, range, if, with, FuncMap, Must, missingkey=error, range over int (Go 1.24), html/template contextual autoescaping, define, block, layouts, template.HTML, go:embed with string, []byte and embed.FS, ParseFS, http.FileServerFS (Go 1.22), single binary web apps.',
    summary='text/template basics, template errors, safe pages with html/template, and one binary web apps with go:embed.',
    keywords=['text/template', 'html/template', 'go:embed', 'embed.FS', 'FuncMap'],
    recap='<p>Templates turn data into text. Use html/template for pages, check templates at start up, and embed templates and files so the program ships as one binary.</p>',
    added='2026-12-15')
