# Under the hood 2.1: idiomatic design. Checked against Effective Go, the Go Code Review Comments wiki (accept
# interfaces, return concrete types, small interfaces, receiver names, package names), the Go Proverbs from Rob Pike's
# 2015 talk (go-proverbs.github.io), the go.dev article "Organizing a Go module" (cmd/ and internal/ layout), the
# Go blog "Errors are values", and Dave Cheney's write up of functional options. Programs run with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-design')
K = Kit()

K.lesson('proverbs', 'The Go way of thinking', f'''
{talk('Every language has a style its community trusts. In Go, the style favours plain, clear code over clever tricks, because code is read far more often than it is written, often by someone new to the team at two in the morning during an outage. Rob Pike, one of the creators of Go, summed the style up in short sayings called the Go Proverbs. Here are the ones you will hear most in code reviews.')}
{table(['Proverb', 'What it means in practice'], [
    ['Clear is better than clever.', 'Write the obvious version first.'],
    ['Do not communicate by sharing memory, share memory by communicating.', 'Prefer channels to pass ownership of data.'],
    ['The bigger the interface, the weaker the abstraction.', 'Keep interfaces to one or two methods, like io.Reader.'],
    ['Make the zero value useful.', 'var mu sync.Mutex and var buf bytes.Buffer work without setup.'],
    ['Errors are values.', 'Handle them with normal code, wrap them, check them with errors.Is and errors.As.'],
    ['Do not panic.', 'Return errors. Keep panic for real programmer bugs.'],
    ['A little copying is better than a little dependency.', 'Do not import a library for one small function.'],
    ['Gofmt style is no one favourite, yet gofmt is everyone favourite.', 'One format ends style arguments.']])}
''', kw=['Go proverbs', 'idiomatic Go', 'clear is better than clever', 'zero value', 'errors are values'])

K.lesson('iface', 'Accept interfaces, return structs', f'''
{talk('A phone charger with a standard USB C plug works with any wall socket that follows the standard. In Go, a function should ask for the smallest interface it needs, such as something that can Save, and return a concrete struct. Then real code passes a database, and a test passes a tiny fake that just remembers calls, with no database at all. In Go the interface usually lives next to the code that uses it, not next to the code that implements it.')}
{gorun('iface', """
package main

import (
	"errors"
	"fmt"
)

type Saver interface {
	Save(name string) error
}

type Signup struct {
	store Saver
}

func NewSignup(s Saver) *Signup {
	return &Signup{store: s}
}

func (s *Signup) Register(name string) error {
	if name == "" {
		return errors.New("name is required")
	}
	return s.store.Save(name)
}

type fakeStore struct {
	saved []string
}

func (f *fakeStore) Save(name string) error {
	f.saved = append(f.saved, name)
	return nil
}

func main() {
	fake := &fakeStore{}
	svc := NewSignup(fake)
	fmt.Println(svc.Register("Asha"))
	fmt.Println(svc.Register(""))
	fmt.Println(fake.saved)
}
""", {8: 'A one method interface, defined where it is used.',
      12: 'The service depends on the behaviour, not on a database type.',
      16: 'Accept an interface, return a concrete pointer.',
      27: 'A fake for tests. It satisfies Saver without saying so.',
      38: 'Inject the fake. Production passes a real database store.'}, title='Small interfaces make code easy to test')}
''', kw=['accept interfaces return structs', 'dependency injection', 'small interfaces', 'fakes', 'testability'])

K.lesson('options', 'Constructors and functional options', f'''
{talk('Some types have many settings: a server has a port, timeouts, TLS and a logger. A constructor with ten parameters is hard to read and breaks callers every time you add one. Functional options solve this. Each option is a small function that changes one field, and the constructor applies them after setting safe defaults. Callers write only what they care about, and you can add options later without breaking anyone.')}
{viz('gooptions')}
{gorun('opts', """
package main

import (
	"fmt"
	"time"
)

type Server struct {
	port    int
	timeout time.Duration
	tls     string
}

type Option func(*Server)

func WithPort(p int) Option {
	return func(s *Server) { s.port = p }
}

func WithTimeout(d time.Duration) Option {
	return func(s *Server) { s.timeout = d }
}

func NewServer(opts ...Option) *Server {
	s := &Server{port: 8080, timeout: 30 * time.Second}
	for _, o := range opts {
		o(s)
	}
	return s
}

func main() {
	a := NewServer()
	b := NewServer(WithPort(9000), WithTimeout(5*time.Second))
	fmt.Println(a.port, a.timeout, a.tls == "")
	fmt.Println(b.port, b.timeout)
}
""", {14: 'An option is a function that changes the server.',
      16: 'Each With function returns one option.',
      25: 'Safe defaults first.',
      26: 'Then apply whatever the caller passed.',
      33: 'No options: defaults only.',
      34: 'Readable at the call site.'}, title='Functional options')}
''', kw=['functional options', 'constructor', 'defaults', 'variadic', 'API design'])

K.lesson('layout', 'Packages and project layout', f'''
{talk('Good packages are like good drawers in a kitchen: each holds one kind of thing and has a short, clear label. Name packages with one lower case word, such as http, order or auth, never util or common. Put programs under cmd, one folder per binary. Put code that other modules must not import under internal, and the Go tool enforces that rule. Start small: one package is fine until it clearly needs splitting.')}
{sh(['shop/',
     '  go.mod',
     '  cmd/',
     '    api/main.go           # the web server binary',
     '    worker/main.go        # a background job binary',
     '  internal/',
     '    order/order.go        # domain types and rules',
     '    order/service.go      # use cases, accepts small interfaces',
     '    postgres/store.go     # a database implementation',
     '    httpapi/handlers.go   # thin HTTP handlers',
     '  migrations/',
     '  Dockerfile'], 'A common layout for a service')}
{table(['Do', 'Avoid'], [
    ['<code>order.New</code>, <code>http.Client</code>', '<code>order.NewOrder</code>, <code>http.HTTPClient</code> (the package name already says it)'],
    ['Short receiver names like <code>(s *Server)</code>', '<code>(this *Server)</code> or <code>(self *Server)</code>'],
    ['Return early on errors', 'Deep if else pyramids'],
    ['<code>internal/</code> for private code', 'Exporting everything'],
    ['Wrap errors with context: <code>fmt.Errorf("load order %d: %w", id, err)</code>', 'Logging and returning the same error twice']])}
''', kw=['project layout', 'cmd', 'internal', 'package names', 'naming', 'code review'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Follow gofmt, short names, early returns.</p>',
        '<p>Small interfaces, accept interfaces return structs, constructors, errors with %w.</p>',
        '<p>Functional options, internal packages, clean service layers, testable designs with fakes.</p>',
        '<p>API stability across versions, module boundaries, designing libraries others depend on.</p>')}
{grow('Write clear Go.', 'Design testable packages.', 'Shape whole systems.')}
{task('opt', 'm', 'Add an option', '<p>Add <code>WithName</code> so that <code>NewBot(WithName("Gopher"))</code> prints <code>Gopher says hi</code>, and the default name stays <code>bot</code>.</p>', """
package main

import "fmt"

type Bot struct{ name string }

type Option func(*Bot)

func NewBot(opts ...Option) *Bot {
	b := &Bot{name: "bot"}
	for _, o := range opts {
		o(b)
	}
	return b
}

func main() {
	b := NewBot()
	fmt.Println(b.name, "says hi")
}
""", """
package main

import "fmt"

type Bot struct{ name string }

type Option func(*Bot)

func WithName(n string) Option {
	return func(b *Bot) { b.name = n }
}

func NewBot(opts ...Option) *Bot {
	b := &Bot{name: "bot"}
	for _, o := range opts {
		o(b)
	}
	return b
}

func main() {
	b := NewBot(WithName("Gopher"))
	fmt.Println(b.name, "says hi")
}
""", 'Gopher says hi\n', 'WithName returns func(b *Bot) that sets b.name.')}
''', kw=['beginner', 'expert', 'options task'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Proverbs</b>: clear over clever, small interfaces, useful zero values, errors are values.',
    '<b>Accept interfaces, return structs</b>. Define interfaces where they are used. Fakes in tests.',
    '<b>Functional options</b> give safe defaults and growable APIs.',
    '<b>Layout</b>: cmd/ for binaries, internal/ for private code, short lower case package names.',
    '<b>Reviews</b>: early returns, wrapped errors, no stutter in names.'],
    'Under the hood 2.2: security.')}
''', kw=['summary'])

K.quiz('e', 'Which is a Go proverb?', ['More is more', 'Clear is better than clever', 'Always use classes', 'Panic often'], 1, 'Clarity.', 'Rob Pike, 2015.')
K.quiz('e', 'Good package name?', ['utils', 'order', 'MyOrders', 'common_stuff'], 1, 'Short and specific.', 'Lower case, one word.')
K.quiz('e', 'Code under internal/ can be imported by?', ['Anyone', 'Only code inside the parent of internal', 'Nobody', 'Only tests'], 1, 'Enforced by Go.', 'Private to the module tree.')
K.quiz('e', 'Usual folder for program entry points?', ['bin/', 'cmd/', 'main/', 'src/'], 1, 'cmd.', 'One folder per binary.')
K.quiz('m', 'Accept interfaces, return?', ['Interfaces', 'Concrete types (structs)', 'Channels', 'Errors'], 1, 'Structs.', 'Callers get full power, functions stay flexible.')
K.quiz('m', 'Where should an interface usually be defined?', ['Next to the implementation', 'In the package that uses it', 'In a global package', 'In main only'], 1, 'Consumer side.', 'Keeps it small.')
K.quiz('m', 'Why functional options?', ['Speed', 'Safe defaults and new options without breaking callers', 'Required by Go', 'Less memory'], 1, 'Growable APIs.', 'Readable calls.')
K.quiz('m', 'order.NewOrder versus order.New?', ['NewOrder is better', 'order.New avoids stutter', 'Same', 'Both wrong'], 1, 'No stutter.', 'The package name is part of the name.')
K.quiz('h', 'Which zero value is ready to use?', ['map[string]int', 'sync.Mutex', 'a nil channel for sending', 'a nil func'], 1, 'Useful zero.', 'A nil map panics on write.')
K.quiz('h', 'What is wrong with logging an error and also returning it?', ['Nothing', 'It gets logged many times up the stack', 'It is slow', 'It panics'], 1, 'Handle once.', 'Wrap and return, log at the top.')
K.quiz('x', 'Interview: how do you make a service testable without a real database?', ['Mock the network', 'Depend on a small interface and inject a fake in tests', 'Use globals', 'Skip tests'], 1, 'Injection.', 'Constructor takes the interface.')

K.calc('e', 'The signup demo calls Register twice, once with an empty name. Items saved?', '1', 'Empty is rejected.', ['Asha saved.', 'Empty name returns an error.', eq('1')], check=1)
K.calc('e', 'NewServer with no options. Port?', '8080', 'Default.', ['Defaults set first.', 'No option changes it.', eq('8080')], check=8080)
K.calc('m', 'A constructor has 6 options. A caller passes 2. How many fields keep defaults?', '4', '6 &minus; 2.', ['Each option sets one field.', '2 changed.', eq('4')], check=4)
K.calc('m', 'An interface has 1 method. A fake needs how many methods to satisfy it?', '1', 'Same count.', ['Small interfaces make fakes tiny.', 'Implement Save only.', eq('1')], check=1)
K.calc('h', 'A 12 method interface is used by 5 tests, each with its own fake. Methods to write?', '60', '12 &times; 5.', ['Every fake must have all 12.', '&times; 5.', eq('60 methods')], check=60)
K.calc('h', 'Split it into 1 method interfaces that each test needs. 5 fakes of 1 method. Methods saved?', '55', '60 &minus; 5.', ['5 &times; 1 = 5.', '60 &minus; 5.', eq('55 fewer')], check=55)

K.must('Proverbs', 'Clear is better than clever. Small interfaces. Useful zero values. Errors are values. Do not panic.')
K.must('Interfaces', 'Accept interfaces, return structs. Define them where used. One or two methods.')
K.must('Constructors', 'NewX(deps) *X. Functional options: type Option func(*X), WithY(v) Option, apply after defaults.')
K.must('Layout', 'cmd/<binary>/main.go, internal/<pkg>, short lower case package names, no util packages.')
K.must('Style', 'Early returns, short receivers, no stutter, wrap with %w, log once at the top.')

T = K.topic(
    slug='go-design', topic='go-design', step=(2, 'Writing great Go', 'go-p2', 'Design, security and careers.', 'Expert'),
    title='Idiomatic design and project layout', short='Idiomatic design', badge='2.1', minutes=40,
    lead='Write Go the way experienced teams do: the Go Proverbs, small interfaces with accept interfaces and return structs, functional options, clear package names and a project layout that grows with you.',
    desc='Idiomatic Go design, Go proverbs, accept interfaces return structs, small interfaces, dependency injection fakes, functional options, constructors, project layout cmd internal, package naming, code review comments',
    summary='Go proverbs, interfaces, functional options and project layout.',
    keywords=['idiomatic Go', 'interfaces', 'functional options', 'project layout', 'proverbs'],
    recap='<p>Small interfaces, concrete returns, safe defaults with options, and clear packages make Go code easy to read and test.</p>',
    added='2026-12-04')
