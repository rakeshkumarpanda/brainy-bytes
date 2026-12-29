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
<h3>The slip on the kitchen wall</h3>
<p>In many kitchens there is a slip of paper on which somebody has written what they learned over 40 years. &ldquo;First salt the water, then the noodles.&rdquo; &ldquo;A sharp knife is safer than a blunt one.&rdquo; &ldquo;Whoever cooks does not wash up.&rdquo; These are not laws. One may do it differently. But whoever does it differently should know why.</p>
<p>The people around Go also have such a slip. Rob Pike, one of the three who invented the language, read it out in a talk in 2015. Since then these sentences come up in every second code review. If somebody writes only &ldquo;clear is better than clever&rdquo; beside your line, then you should know what they mean.</p>
{table(['Proverb', 'What it means in practice'], [
    ['Clear is better than clever.', 'Write the obvious version first.'],
    ['Do not communicate by sharing memory, share memory by communicating.', 'Prefer channels to pass ownership of data.'],
    ['The bigger the interface, the weaker the abstraction.', 'Keep interfaces to one or two methods, like io.Reader.'],
    ['Make the zero value useful.', 'var mu sync.Mutex and var buf bytes.Buffer work without setup.'],
    ['Errors are values.', 'Handle them with normal code, wrap them, check them with errors.Is and errors.As.'],
    ['Do not panic.', 'Return errors. Keep panic for real programmer bugs.'],
    ['A little copying is better than a little dependency.', 'Do not import a library for one small function.'],
    ['Gofmt style is no one favourite, yet gofmt is everyone favourite.', 'One format ends style arguments.']])}
<h3>Taking three of them apart</h3>
<p>&ldquo;Clear is better than clever.&rdquo; You find a line that does everything in one, with three functions inside each other and a trick with bits. You are proud of it. In four months somebody is sitting there at two in the morning, the shop is down, and they are reading your line. Perhaps this somebody is you. Code is written once and read a hundred times. Write it for the one who is tired.</p>
<p>&ldquo;A little copying is better than a little dependency.&rdquo; You need a function that pads a text on the left with spaces. There is a package for it. It has eleven lines, and it brings along three others. If one day it disappears or somebody takes it over, then your program does not build any more. This really happened, in 2016, in the JavaScript world, and thousands of projects stood still for hours because of eleven lines. So copy the eleven lines.</p>
<p>&ldquo;The bigger the interface, the weaker the abstraction.&rdquo; If you say, &ldquo;I need somebody who can drive a car, cook, speak Japanese and repair roofs,&rdquo; then there are perhaps five people in the world. If you say, &ldquo;I need somebody who can drive a car,&rdquo; then you have a choice. <code>io.Reader</code> has a single method. For this reason there are hundreds of things that fit.</p>
<h3>When one may break them</h3>
<p>&ldquo;Do not panic.&rdquo; Except if when starting a setting is missing without which nothing works. Then stop at once and loudly. &ldquo;Errors are values&rdquo; does not mean that one has to give back each one. At the outermost edge somebody has to deal with it.</p>
<p>The sentences are good for asking a question, not for ending a conversation. &ldquo;Is this clear?&rdquo; helps. &ldquo;This breaks proverb 1&rdquo; does not.</p>
''', kw=['Go proverbs', 'idiomatic Go', 'clear is better than clever', 'zero value', 'errors are values'])

K.lesson('iface', 'Accept interfaces, return structs', f'''
<h3>Somebody with a driving licence</h3>
<p>A bakery is looking for somebody to deliver bread. In the advertisement it says, &ldquo;driving licence required&rdquo;. It does not say, &ldquo;Mr Horvath from Station Street&rdquo;. If he falls ill, then somebody else can drive. And during a trial run it can even be the baker&rsquo;s daughter with a toy car who takes the round on the map.</p>
<p>A function should be modest in the same way. It says what the thing has to be able to do, and not which thing it wants.</p>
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
<h3>Signing up without a database</h3>
<p><code>Signup</code> needs a place where a name can be saved. It asks for a <code>Saver</code>, a thing with one method, <code>Save</code>. That is all it says. In real operation somebody hands it a database. In the test it is given a <code>fakeStore</code>, eight lines long, which only remembers what it was told.</p>
<p>The first call: <code>&lt;nil&gt;</code>, everything went well. The second with an empty name: <code>name is required</code>. And in the end <code>[Asha]</code>. This last line is the important one. The test can ask afterwards what was really saved. The empty name did not reach the store at all. Without a database, without a network, in a millionth of a second.</p>
<h3>Accept interfaces, return structs</h3>
<p>Look at <code>NewSignup</code>. A Saver goes in, an interface. A <code>*Signup</code> comes out, a real thing. Why not an interface for coming out as well? Because then you would decide for others what they need. If you return the real thing, whoever calls it sees all the methods, and can pick out the one that they need for their own small interface.</p>
<p>In Go the one who fulfils an interface does not have to know that it exists. The fake does not say anywhere, &ldquo;I am a Saver.&rdquo; It simply has the method. For this reason the interface belongs with the one who uses it. People who come from Java put it beside the database, with 24 methods, because the database can do 24 things. Then each test needs a fake with 24 methods, of which 23 are empty.</p>
<h3>Not too early</h3>
<p>Do not write an interface for something of which there is only one. &ldquo;One could exchange it one day&rdquo; is not a reason. The reason is the second one, and the test fake counts as a second. You can add it later in five minutes, precisely because nobody has to declare anything.</p>
<h3>Where are the seams</h3>
<p>If you sew a jacket, then it is decided at the beginning where the seams are. There one can take it apart later. In a program the interfaces are the seams. Put them where something from outside comes in: database, clock, mail, payment, another service. These are the places where a test needs something false.</p>
<p>Between two parts of your own logic you mostly need none. There one simply calls the function. A jacket with 90 seams does not become better, only stiffer. For a normal service three to five are enough. Count yours. If there are 40, then ask of each when it was last used for exchanging something.</p>
''', kw=['accept interfaces return structs', 'dependency injection', 'small interfaces', 'fakes', 'testability'])

K.lesson('options', 'Constructors and functional options', f'''
<h3>Ordering a sandwich</h3>
<p>There are shops in which you have to answer eleven questions before you get a sandwich. White or dark? Toasted? Which cheese? And there are shops in which you say, &ldquo;One sandwich, please,&rdquo; and you get a good one. And if you want something special you say, &ldquo;But without gherkins.&rdquo;</p>
<p>A server has a port, timeouts, a certificate, a logger. If one puts all of this into the brackets, then it looks like this: <code>NewServer(9000, 5, "", nil, true, false, 0)</code>. Nobody knows what the second false means. And when a ninth thing is added, everything is red everywhere.</p>
{viz('gooptions')}
<h3>Defaults first, then the wishes</h3>
<p>In the animation it starts with a normal sandwich. Port 8080, no TLS, 30 seconds, the standard logger. Then one wish comes after another. <code>WithPort(9000)</code> changes the port. <code>WithTimeout</code> the time. What nobody mentions stays as it is.</p>
<p>Untick all of them. The server works nevertheless. This is the real test for good defaults: does it work if one says nothing at all, and is it safe? A server with no timeout would work too, but not for long.</p>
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
<h3>A function that hands back a function</h3>
<p><code>WithPort(9000)</code> does not change anything yet. There is no server at this point at all! It gives back a small slip, &ldquo;when you get a server, set the port to 9000.&rdquo; <code>NewServer</code> builds one with the defaults, takes the slips one after the other, and does what is written on them. In the function the 9000 is still known, since a closure keeps what was around it.</p>
<p><code>8080 30s true</code>: nothing said, everything standard. <code>9000 5s</code>: two wishes. When calling, one can read what is meant, without looking anything up.</p>
<h3>Is there something simpler</h3>
<p>Yes, a struct. <code>NewServer(Config{{Port: 9000}})</code>. This is shorter, and it is often enough. The catch: if somebody leaves out the port, it is 0. Is this 0 now &ldquo;I said nothing&rdquo; or &ldquo;I would like 0&rdquo;? With settings for which 0 makes sense one cannot tell the difference. With options one can.</p>
<p>For your own program, which only you use, take the struct. For a package that others use and that is going to grow, take options. For two settings take two ordinary parameters. The sandwich shop with eleven questions is bad, but so is one which needs a form for &ldquo;with butter&rdquo;.</p>
<h3>Options that can say no</h3>
<p>What if somebody writes <code>WithPort(-5)</code>? In the example it is simply set, and the mistake only shows itself later, somewhere else. For this reason many packages have options that return an error, <code>type Option func(*Server) error</code>, and <code>NewServer</code> then gives back <code>(*Server, error)</code>. The mistake is reported at the place at which it was made.</p>
<p>And notice the order. If two options change the same thing, then the last one wins. This is useful. A package can have a list of options for the company, and each program appends its own. But write it in the comment. Otherwise somebody will be puzzled that <code>WithTimeout(5s)</code> has no effect, because <code>WithSafeDefaults()</code> stands behind it.</p>
''', kw=['functional options', 'constructor', 'defaults', 'variadic', 'API design'])

K.lesson('layout', 'Packages and project layout', f'''
<h3>The shared garage</h3>
<p>Four neighbours share a garage with tools. On one box it says &ldquo;Bicycle&rdquo;. On another &ldquo;Garden&rdquo;. And then there is one on which it says &ldquo;Miscellaneous&rdquo;. In it there are 200 things, and nobody ever finds anything. Each time when somebody did not know where to, it went in there.</p>
<p>In code this box is called <code>utils</code>, <code>common</code> or <code>helpers</code>. After two years it has 4,000 lines, and everything depends on it.</p>
<p>A package has a name that says what is in it. <code>order</code>, <code>auth</code>, <code>invoice</code>. One word, in small letters. If you do not find a name, then what you want to put into it probably does not belong together.</p>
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
<h3>Going through the folders</h3>
<p><code>cmd/</code> has a subfolder for each program that one can start. Here there are two, the web server and a worker for things in the background. The <code>main.go</code> in it is short. It reads the settings, puts the parts together, starts.</p>
<p><code>internal/</code> is a word that Go itself knows. What lies below it can only be used by this project. If somebody from outside tries to import it, the compiler refuses. This is freedom for you. You can rebuild everything in there tomorrow, and nobody can complain.</p>
<p>Inside it is sorted by what it is about. <code>order</code> knows what an order is and which rules apply. It knows nothing about SQL and nothing about HTTP. <code>postgres</code> knows how one saves it. <code>httpapi</code> knows how one translates requests. The arrows point inwards: postgres knows order, but order does not know postgres. This means that one can exchange the database without touching the rules.</p>
{table(['Do', 'Avoid'], [
    ['<code>order.New</code>, <code>http.Client</code>', '<code>order.NewOrder</code>, <code>http.HTTPClient</code> (the package name already says it)'],
    ['Short receiver names like <code>(s *Server)</code>', '<code>(this *Server)</code> or <code>(self *Server)</code>'],
    ['Return early on errors', 'Deep if else pyramids'],
    ['<code>internal/</code> for private code', 'Exporting everything'],
    ['Wrap errors with context: <code>fmt.Errorf("load order %d: %w", id, err)</code>', 'Logging and returning the same error twice']])}
<h3>Names that do not stutter</h3>
<p>The package name always stands in front. So <code>order.New</code> and not <code>order.NewOrder</code>. One would read &ldquo;order new order&rdquo;. And <code>http.Client</code>, not <code>http.HTTPClient</code>. Read it out loud. If you stutter, take a word away.</p>
<p>&ldquo;Return early on errors.&rdquo; With an error, go out at once. The normal way then runs straight down along the left edge, and somebody who is reading can skip everything that is indented. If the normal case is five levels deep, then one has to remember five conditions.</p>
<h3>Begin smaller</h3>
<p>This structure is for a service with several people. For a tool with 300 lines take one folder with three files. Whoever begins with twelve empty folders spends the first week thinking about where something belongs. Divide it up when it hurts. Moving things around in Go is easy, since the compiler shows you every place that you have forgotten.</p>
<h3>The circle that is not allowed</h3>
<p>If <code>order</code> imports <code>customer</code> and <code>customer</code> imports <code>order</code>, then Go refuses. <code>import cycle not allowed</code>. At first this is annoying. After a year one is grateful for it.</p>
<p>A circle means that neither can be understood or tested without the other. They are in reality one single package. So either put them together. Or ask what one of them wants from the other. Mostly it is one small thing. Then <code>order</code> describes it as a small interface, &ldquo;I need something that tells me the address for a customer number&rdquo;, and no longer has to know <code>customer</code> at all. In main somebody plugs the two together. The compiler has forced you to do something that you would have been glad about in the end anyway.</p>
''', kw=['project layout', 'cmd', 'internal', 'package names', 'naming', 'code review'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Follow gofmt, short names, early returns.</p>',
        '<p>Small interfaces, accept interfaces return structs, constructors, errors with %w.</p>',
        '<p>Functional options, internal packages, clean service layers, testable designs with fakes.</p>',
        '<p>API stability across versions, module boundaries, designing libraries others depend on.</p>')}
{grow('Write clear Go.', 'Design testable packages.', 'Shape whole systems.')}
<h3>How long does a change take</h3>
<p>There is a simple way of measuring whether a design is good. Take the last three wishes and count how many files had to be touched for each.</p>
<p>&ldquo;Orders should have a note.&rdquo; With a good division: the struct, the table, the request. Three files. If there were eleven, then the knowledge about what an order is has been spread out over eleven places.</p>
<p>And count how long the test takes. If you want to check the rule &ldquo;from 50 there is no charge for delivery&rdquo; and for that you need a running database, then the rule is in the wrong place. Rules should be able to be tested in a millionth of a second. If a team runs 2,000 tests and each needs 50 thousandths because of the database, these are 100 seconds. People then no longer run them after each change but once per day. And then a mistake is not found after one minute but after eight hours.</p>
<h3>A second example: the bicycle cooperative in Ghent</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a former tram depot in Ghent eleven people repair bicycles together. When Lieselot Claes joined, there was one big workshop in which everybody did everything.</p>
<p>At the entrance there now hangs a board with seven sentences. The first is, &ldquo;Repair it in such a way that the next person can take it apart.&rdquo; Wout had once mounted a gear cable in a brilliant way, through the inside of the frame and with a knot of his own. It lasted for two years. When it broke, he was on holiday in Portugal, and three people stood around the bicycle for an afternoon. &ldquo;It was clever,&rdquo; says Lieselot. &ldquo;This was the problem with it.&rdquo;</p>
<p>When somebody is needed for test rides, the slip says, &ldquo;can ride a bicycle&rdquo;. Before that it said, &ldquo;Joris&rdquo;. Joris is tall. When he was away, small bicycles remained standing for a week. For practising with the invoice program they even have a &ldquo;customer&rdquo; made of cardboard called Fernand. He brings a bicycle, he pays, he never complains. New members learn the whole procedure with him in one afternoon, without a single real customer having to wait.</p>
<p>Whoever brings a bicycle for a service used to get a form with 23 questions. Which oil? Which pressure in the tyres? Most people looked at it helplessly and wrote &ldquo;normal&rdquo; 23 times. Now one gets the normal service, and beside it there is a line, &ldquo;Would you like anything different?&rdquo; &ldquo;Five bar in the tyres.&rdquo; Good. When they started to offer a new kind of chain, nobody had to print a new form.</p>
<p>The worst was the green cupboard. &ldquo;Various&rdquo; was written on it. Whoever did not know where something belonged put it in there. When they moved the cupboard, they found nine bottom bracket tools in it. They had bought a tenth one the week before. Now each cupboard has one word on it. &ldquo;Brakes.&rdquo; &ldquo;Wheels.&rdquo; &ldquo;Electrical.&rdquo; If something does not fit anywhere, then this is discussed on Friday. Mostly it turns out that nobody needs it.</p>
<p>And there is a door on which it says &ldquo;members only&rdquo;. Behind it everything is moved around every few months, because somebody has a better idea. &ldquo;In front of the door I am careful with changes,&rdquo; says Lieselot. &ldquo;There are 400 people who know where the pump is.&rdquo;</p>
<p>When somebody recently wanted to open a second workshop with the same rules, two people and 20 bicycles, she advised them against it. &ldquo;Take a table,&rdquo; she said. &ldquo;When you begin to look for the pliers, get a cupboard.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Good design means many layers.&rdquo; Some projects have a handler that calls a service, which calls a manager, which calls a repository, which calls the database, and in each of the four functions there is one line, &ldquo;pass it on&rdquo;. Whoever wants to know what happens has to open five files. A layer has to earn its place. It decides something, translates something, or protects something. If it only passes on, then take it out. In Go it is no disgrace if a handler talks to the database directly, as long as the program is small.</p>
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
<p>Take one of your own projects and look for three things. A box with &ldquo;Miscellaneous&rdquo; on it. An interface with more than three methods. A function with more than four parameters. Decide for each what you would do about it, or whether it is all right as it is.</p>
<p>And say in your own words what <code>WithPort(9000)</code> gives back. If you say, &ldquo;a server&rdquo;, then go back to the sandwich. If you say, &ldquo;a slip with a wish on it, for later&rdquo;, then you have it.</p>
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
