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
<h3>The invitation with gaps</h3>
<p>You are inviting 80 people to a wedding. Nobody writes 80 letters by hand. One prints a card, &ldquo;Dear ____, we are looking forward to seeing you on 14 May&rdquo;, and fills in the name. The text is written once, the names come from a list.</p>
<p>A template is this card. In Go the gaps are called <code>{{{{.Name}}}}</code>. Two curly brackets, a dot, and which field is to go in. The dot means, &ldquo;What I have been given here.&rdquo;</p>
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
<h3>A bill from a sweet shop</h3>
<p>The template looks a little wild at first. Take it line by line.</p>
<p><code>{{{{.Shop | upper}}}}</code>. The name of the shop, sent through a function that makes capital letters out of it. The stroke is a pipe. What comes from the left flows to the right. SHARMA SWEETS.</p>
<p><code>{{{{range ...}}}}</code> goes through the list, one line for each item. In it there is a small calculation, 4 ladoos at 15 make 60. And <code>printf "%-8s"</code> from the chapter on fmt, so that it stands neatly below one another.</p>
<p><code>{{{{else}}}}</code> in the middle of a range is something special. It is for the case that the list is empty. Look at the second bill: &ldquo;No items.&rdquo; Most programs show an empty page here, and people think that something is broken.</p>
<p><code>{{{{if .Paid}}}}</code>: thank you, or please pay at the counter. And at the end three small stars, because since Go 1.24 one can also go through a number.</p>
<p>One template, two completely different bills.</p>
<h3>Bringing your own functions</h3>
<p><code>upper</code>, <code>add</code> and <code>total</code> do not exist in the template by themselves. They come from a small list, a <code>FuncMap</code>, which is handed over before reading it in. Keep such functions small. As soon as in the template it is being decided who gets a discount, nobody will find it there any more. A template is for how it looks. What is true is worked out before.</p>
{table(['Action', 'What it does'], [
    ['<code>{{.Name}}</code>', 'Print a field of the current data'],
    ['<code>{{if .Paid}} ... {{else}} ... {{end}}</code>', 'Choose text by a condition'],
    ['<code>{{range .Items}} ... {{else}} ... {{end}}</code>', 'Loop, with text for an empty list'],
    ['<code>{{with .Address}} ... {{end}}</code>', 'Change the dot to a value, skip if empty'],
    ['<code>{{.Name | upper}}</code>', 'Pipe a value into a function'],
    ['<code>{{- .Name -}}</code>', 'Trim the spaces and new lines around an action']])}
<h3>The spaces that nobody ordered</h3>
<p>If you write <code>{{{{if}}}}</code> in a line of its own, then the line is empty in the result, but it is there. Suddenly there are gaps in the letter. With a minus sign in the bracket, <code>{{{{-</code> or <code>-}}}}</code>, Go eats up all the spaces and line breaks on this side. It takes some trying out. On a web page nobody sees it. In an email or a configuration file they do.</p>
<h3>The same card for a machine</h3>
<p>Templates are not only for people. A program needs a settings file for each of 40 servers, and only the name and the port are different. One template, a list, a loop. In the Go world there is also a lot of code that was written by templates. A table with all the currencies turns into a Go file with 170 constants. On such a file there is a line at the top, &ldquo;Code generated ... DO NOT EDIT&rdquo;. Whoever changes something in it by hand loses it with the next run.</p>
<p>For JSON, on the other hand, do not take a template. As soon as there is a quotation mark in a name, the result is broken. For this there is Marshal. A template knows nothing about the rules of what it is writing. The only one that does is its sister for HTML, and she comes in a moment.</p>
''', kw=['text/template', 'template actions', 'pipeline', 'range', 'if else', 'FuncMap', 'template.Must', 'Execute', 'Helm'])

K.lesson('errors', 'When templates go wrong', f'''
<h3>Checked twice</h3>
<p>A printer first checks the card: is there a beginning and an end to each gap? Then they print. And only when filling it in does it turn out that in the list there is no column &ldquo;Nmae&rdquo;.</p>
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
<h3>Three ways of going wrong</h3>
<p>The first: a bracket is missing. <code>Parse</code> notices it at once. <code>bad character U+007D '}}'</code>. This is the good case, as it already happens when starting.</p>
<p>The second: the field is spelled wrongly, <code>Nmae</code>. Parse sees nothing wrong with it. It does not know yet what will be put in. Only when executing does it say, &ldquo;can&rsquo;t evaluate field Nmae&rdquo;. And now look at the output more closely. <code>Hi exec error: ...</code>. The &ldquo;Hi &rdquo; had already gone out! With a web page this means that half of it is with the user, and then it stops. In the middle of a table. With the status 200, &ldquo;all is well&rdquo;, because this has been sent long ago.</p>
<p>The third: with a map there is no error at all. <code>City: &lt;no value&gt;</code>. This is what is then written in the email to 40,000 customers. With <code>missingkey=error</code> it becomes a proper error.</p>
{steps('Safe rendering habits', ['Parse all templates once at start up with template.Must.', 'Execute into a bytes.Buffer, then write it to the response only if err is nil.', 'Use Option("missingkey=error") for maps.', 'Test every template with sample data in a unit test.'])}
<h3>The trial print</h3>
<p>The most important habit is the second one. Do not print directly on the good paper. First into a buffer, <code>var buf bytes.Buffer</code>, then look whether there was an error. If not, everything goes out in one piece. If there was, you still have the full choice. You can send a clean error page with a 500. Three lines more, and never again half a page.</p>
<p>And the unit test for each template with real sample data takes five lines. It would have found &ldquo;Nmae&rdquo; before anybody saw it.</p>
<h3>Finding the place</h3>
<p>The error message in the output is long, but it is good. <code>template: t:1:5: executing "t" at &lt;.Nmae&gt;</code>. Which template, which line, which column, and at which piece. With forty templates this is worth a lot. So give them names that one recognises, &ldquo;invoice.html&rdquo; and not &ldquo;t&rdquo;.</p>
<p>A second kind of message is <code>nil pointer evaluating</code>. In the data there was a customer without an address, and the template wanted <code>.Address.City</code>. For this there is <code>{{{{with .Address}}}}</code>. It goes in only if there is something there, and with an <code>else</code> one can write &ldquo;no address known&rdquo;. Go through your template and ask at each second dot: can the first be missing?</p>
''', kw=['parse error', 'execute error', 'missingkey=error', 'bytes.Buffer', 'template testing', '<no value>'])

K.lesson('html', 'Safe web pages with html/template', f'''
<h3>The guest book</h3>
<p>In a hotel a guest book is lying open. Guests write in it, &ldquo;It was lovely.&rdquo; The next guest reads it. This is harmless, because paper cannot do anything.</p>
<p>On a web page it is different. If somebody writes into a comment not &ldquo;lovely&rdquo; but a piece of program, and the page simply passes it on, then this program runs with everybody who reads the comment. In their browser, with their login. The attack is called cross site scripting.</p>
<p>The cure is that the page shows the text and does not carry it out. For this the special characters have to be rewritten. A less than sign is replaced by a small code word that means &ldquo;less than sign&rdquo;. The browser then paints a less than sign and does not begin a command.</p>
{viz('gohtmlesc')}
<h3>The same text in four places</h3>
<p>In the animation somebody has entered a script tag. Now this value stands in four places on the page, and in each something else is dangerous.</p>
<p>In ordinary text it is the angle brackets. In an attribute it is the quotation mark, since it would end the attribute. In an address it is the & and the space. In a script it is quotation marks and brackets, and there one has to write them completely differently again.</p>
<p>If one wanted to do this by hand, one would have to think of the right one of four methods at each place. Once in 300 places one is wrong, and this is enough. <code>html/template</code> reads the page, understands at which place it is at the moment, and takes the right one. Nobody has to think of it.</p>
<p>Tick the box for text/template. The same input, and it goes through untouched. The two packages have the same names for everything. The only difference is one word in the import. This is the reason for which one looks at this line first in every review.</p>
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
<h3>Going through the page</h3>
<p>The product is called <code>Tea &amp; "Biscuits"</code>, a completely honest name. In the heading the & and the quotation marks have become code words, look at the first lines of the output. In the address it is <code>Tea%20%26%20%22Biscuits%22</code>. In the script a text in quotation marks. Three different clothes for the same name, and none of it stands in the template.</p>
<p>And the review with the script tag stands on the page as text. Everybody can read what somebody tried there. It does not run.</p>
<h3>Building pages from parts</h3>
<p>A newspaper has the same head and foot on each page. In between the story changes. <code>define</code> gives a piece a name. <code>template</code> inserts it. <code>block</code> inserts it as well and brings along something of its own in case nobody supplies one. In the example the page has the title &ldquo;Shop&rdquo;, and the product page replaces it with its own.</p>
<p>So you write the head once. If the menu gets a new entry, you change one file and not 40.</p>
{note('Never turn escaping off by wrapping user input in <code>template.HTML</code>. That type tells html/template the text is already safe, so any script inside it runs. Use it only for HTML your own code produced.', 'warn')}
<h3>The way out that one should leave closed</h3>
<p>There is a type <code>template.HTML</code>. With it you say, &ldquo;This text is safe, do not touch it.&rdquo; This is needed for a text that you have made from Markdown yourself, for instance. But each time it appears, somebody has switched off the protection. If in it there is something that a user has typed, then the hole is open again. Search for it in your project. Each place needs a reason that one can say in one sentence.</p>
{see('golang', 'go-security', 'Cross site scripting', 'The security chapter shows the same attack against text/template.')}
<h3>What the protection does not do</h3>
<p>It does not make a wrong thing right. If you put a link into the page that a user has typed in, then the package looks at how it begins. With <code>javascript:</code> it writes <code>#ZgotmplZ</code> instead. This funny word is a warning. If you see it on a page, then somebody has tried to put something in a place where it does not belong, perhaps you yourself.</p>
<p>And it protects only this one page. If the same review is sent as JSON to an app that writes it into the page with <code>innerHTML</code>, then the hole is there again, on the other side. Each place that shows something foreign has to do its own rewriting. A second lock is a line in the header, the Content Security Policy, which tells the browser from where programs may come at all. You will find it in the chapter on security.</p>
''', kw=['html/template', 'contextual autoescaping', 'XSS', 'define', 'block', 'template', 'layout', 'ExecuteTemplate', 'template.HTML'])

K.lesson('embed', 'Ship files inside the binary with go:embed', f'''
<h3>The rucksack that is already packed</h3>
<p>A mountain guide tells you, &ldquo;Come with a rucksack in which there is everything. In the hut there is nothing.&rdquo; Whoever arrives and says, &ldquo;The map is still in the car,&rdquo; has a problem.</p>
<p>A Go program is one single file, and this is one of its great advantages. Copy it over, start it, finished. But a web app also needs templates, pictures and CSS. If these are lying beside it in a folder, then there are suddenly 60 files. And one day one of them is forgotten when copying.</p>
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
<h3>The comment that does something</h3>
<p><code>//go:embed templates/*.tmpl</code> directly above a variable. It looks like a comment and is an instruction to the compiler. When building, it takes the files and puts them into the program. No space between the two strokes and the word, otherwise it really is only a comment.</p>
<p>There are three examples in it. A single text file in a <code>string</code>, the version. A few templates in an <code>embed.FS</code>. A whole folder with CSS. An <code>embed.FS</code> behaves like a hard disk that one can only read. You have met the interface for this in the chapter on files, and so everything that can deal with files can deal with it.</p>
<h3>The proof</h3>
<p>Look at the second command. The program is built. Then templates, static and version.txt are moved away. Then it is started. <code>version: 1.4.2</code>. It still knows it. Everything is in the rucksack.</p>
<p>In between there are the three requests. The home page with two sweets, the CSS with the right label <code>text/css</code>, and a file that does not exist, 404.</p>
{table(['Rule', 'Why'], [
    ['The comment goes right above a package level <code>var</code>', 'Embedding happens at build time, not inside functions'],
    ['Import <code>embed</code>, even as <code>_ "embed"</code> for string and []byte', 'The compiler needs the package'],
    ['Paths are relative to the package folder, and cannot use <code>..</code>', 'A package can only embed its own files'],
    ['Files starting with . or _ are skipped unless you write <code>all:</code>', 'So .git and editor files are not shipped by accident'],
    ['Embedded files are read only', 'They are part of the program']])}
<h3>What does not belong in the rucksack</h3>
<p>Passwords and keys. Whoever has the program can get them out again, with a tool that is on every computer. Files that change while it is running, such as uploaded pictures. The rucksack is sewn shut. And things that are very large. A film of 2 gigabytes makes a program of 2 gigabytes, and with each start it is moved around.</p>
<p>While you are working on a page, it is annoying to have to rebuild for each changed letter. Many people therefore read from the real folder with <code>os.DirFS("templates")</code> while they are developing, and from the embedded one in real operation. Both fit the same interface, so it is one line.</p>
<h3>The number on the soles of the shoes</h3>
<p>The <code>version.txt</code> in the example has a use that goes further than it seems. If a customer rings up, the first question is, &ldquo;Which version do you have?&rdquo; With a small page <code>/version</code> or a command <code>--version</code> this takes five seconds.</p>
<p>There is even something more convenient. Go writes by itself into each program from which state of the project it was built. <code>debug.ReadBuildInfo()</code> gives it back, with the number of the commit and whether there were changes that had not been saved. If it says &ldquo;modified=true&rdquo;, then somebody built it on their own computer from something that nobody else has. You would like to know this before you search for a fault for two hours in code that is not running there at all.</p>
''', kw=['go:embed', 'embed.FS', 'embed string', 'ParseFS', 'FileServerFS', 'single binary', 'static files', 'all: prefix', 'io/fs'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Fill a text/template with a struct. Use if and range.</p>',
        '<p>FuncMap, Must, render into a buffer, missingkey=error.</p>',
        '<p>html/template layouts with define and block, contextual escaping, embedding templates and static files.</p>',
        '<p>Template caches per page, hot reload in development with os.DirFS and embed in production, code generation with go generate and text/template.</p>')}
{grow('Fill blanks.', 'Build safe pages.', 'Ship one binary.')}
<h3>When the page goes to the browser finished</h3>
<p>Today many pages are built in the browser, with React for example. The server sends only data. Is it then still worth learning templates? Calculate. A page with React first loads the program, often 300 kilobytes, starts it, then asks for the data, then paints. On an old telephone with a weak connection, this takes three to four seconds. A finished page from a template is 15 kilobytes and is there after half a second.</p>
<p>For an application in which somebody works for hours, with drag and drop, React is right. For a shop, a blog, an administration page with a table and a form, the template is quicker, simpler, and it still works in ten years. And for emails there is no choice at all. In them no program runs.</p>
<h3>A second example: the labels of the cheese ripener in Gruyères</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Madeleine Oberson ripens cheese in Gruyères, 3,000 wheels in a cellar. Each gets a label. In the past she wrote them by hand. Then her son had cards printed with gaps. &ldquo;Cheese: ____. Dairy: ____. Turned on: ____.&rdquo;</p>
<p>On the first card one gap had no end line. The printer rang up before he printed it. On the second there was &ldquo;Diary&rdquo; instead of &ldquo;Dairy&rdquo;. That only came out when Madeleine was standing in the cellar with 200 cards and wanted to enter something, and somebody asked whether she was now writing a diary about each cheese.</p>
<p>For the first large delivery the son filled in the cards directly at the wheel. At number 140 he noticed that in the list there was no date for this dairy. 139 wheels had finished labels, one had half of one, the rest none. The lorry was waiting. Since then he fills in all of them at the kitchen table first. Only if the pile is complete does he go down.</p>
<p>When there is no entry, the old cards had nothing there. One customer thought that the cheese had never been turned. Now it says, &ldquo;No turning yet, delivered this week.&rdquo;</p>
<p>In summer visitors are allowed to write a card themselves for a wheel that they buy. It is then hung on it and stays there until they collect it. In the first year the helpers in the cellar did what stood on the cards. Somebody had written, &ldquo;Please send to my brother-in-law,&rdquo; with the address. This was still nice. Somebody else had written, &ldquo;Give the bearer of this card two more wheels.&rdquo; The helper did it. After this the visitors&rsquo; cards were put into a transparent sleeve with the word &ldquo;Greeting&rdquo; on it. Whatever stands in the sleeve is read and not carried out.</p>
<p>One export went to Japan. The dairy was called &ldquo;Bise & Fils&rdquo;. On the customs form the & had to be written out, on the pallet in the barcode it was a number, on the label it stayed as it was. Madeleine wanted to do it by hand. After the third pallet everything was mixed up. &ldquo;Say to each form which form it is,&rdquo; said her son, &ldquo;and then let it do it by itself.&rdquo;</p>
<p>And when she drives to the market in Lausanne, everything is in one box. Labels, pen, scales, float, tablecloth. Her neighbour from the next stall once left the scales at home. She guessed the weight for the entire day. She was good at it, but nobody believed her.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I can escape the text myself, I will just replace the angle brackets.&rdquo; For the ordinary text this is enough. For an attribute it is not. For an address it is not. For a script it is not at all. And then there are characters of which you have never heard. This is work for a machine that knows each place. If you see somewhere that somebody has written their own function <code>cleanHTML</code>, then you have probably found the hole that they wanted to close.</p>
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
<p>Take a letter that you get regularly, the telephone bill for instance. What is fixed text, where are gaps? Is there a list in it? Is there a sentence that only appears sometimes? What would it say if the list were empty?</p>
<p>And explain why the same name looks different in four places on a page. If the word &ldquo;customs form&rdquo; or &ldquo;barcode&rdquo; comes up in your explanation, you have remembered the cheese.</p>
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
