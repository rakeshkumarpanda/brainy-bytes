# Standard library 3.2: structured logging with log/slog. Checked against the log/slog package docs (Logger, Handler,
# TextHandler, JSONHandler, HandlerOptions with Level, AddSource and ReplaceAttr, Attr, Group, With, WithGroup,
# LogValuer, LevelVar, the Context methods), the Go 1.21 release notes (log/slog added), the Go 1.24 release notes
# (DiscardHandler), the Go 1.26 release notes (NewMultiHandler), the go vet slog analyzer, and the testing/slogtest
# package. Every program is a real run with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh, see

chapter('go-slog')
K = Kit()

K.lesson('why', 'From log lines to structured logs', f'''
<h3>The notes of the night nurse</h3>
<p>In a ward there is a book in which the night nurses write. &ldquo;Mr Olsen was restless, gave him tea, temperature somewhat raised, I think 38 or so.&rdquo; The next one writes, &ldquo;Olsen 38.4 at 3 am.&rdquo; Somebody else, &ldquo;Room 7: fever.&rdquo; In the morning the doctor wants to know who had a temperature above 38 last night. She has to read 14 pages. And did she find everybody?</p>
<p>In the next ward there is a sheet with boxes. Time, room, name, temperature. The same question takes four seconds.</p>
<p>A program that runs on a server writes such a book as well, the log. When something goes wrong at night, it is often all that you have. In the past it was full of sentences. Since Go 1.21 there is <code>log/slog</code>, with boxes. The s stands for structured.</p>
{gorun('basics', """
package main

import (
	"log"
	"log/slog"
	"os"
)

// noTime removes the time field so this page prints the same thing every run
func noTime(groups []string, a slog.Attr) slog.Attr {
	if a.Key == slog.TimeKey && len(groups) == 0 {
		return slog.Attr{}
	}
	return a
}

func main() {
	log.SetFlags(0)
	log.SetOutput(os.Stdout)
	log.Printf("order %d failed for %s: %s", 1042, "asha", "card declined")

	opts := &slog.HandlerOptions{ReplaceAttr: noTime}
	text := slog.New(slog.NewTextHandler(os.Stdout, opts))
	text.Info("order failed", "order", 1042, "user", "asha", "reason", "card declined")

	jsonLog := slog.New(slog.NewJSONHandler(os.Stdout, opts))
	jsonLog.Info("order failed", "order", 1042, "user", "asha", "reason", "card declined")

	jsonLog.Debug("cart details", "items", 3)
	jsonLog.Warn("slow payment gateway", slog.Int("ms", 2300))
	jsonLog.Error("gateway down", slog.String("gateway", "upi"), slog.Bool("retry", true))

	jsonLog.Info("odd args", "order", 1042, "lonely")
}
""", {10: 'Only for this page: drop the time so the output is the same on every run.', 20: 'The old log package: one sentence, hard for a machine to search.', 23: 'TextHandler writes key=value pairs.', 26: 'JSONHandler writes one JSON object per line.', 29: 'Debug is below the default Info level, so nothing is written.', 30: 'Typed attributes: no chance of a missing value.', 33: 'A key without a value is shown as !BADKEY. go vet catches this.'}, title='The same event with log, TextHandler and JSONHandler')}
<h3>The same event three times</h3>
<p>An order has failed. First with the old package: <code>order 1042 failed for asha: card declined</code>. A person can read it nicely. But if you want to count how many orders failed because of the card yesterday, then you have to search in sentences, and each colleague writes the sentence a little differently.</p>
<p>Second with the TextHandler: <code>level=INFO msg="order failed" order=1042 user=asha reason="card declined"</code>. For each value there is a name in front of it. A person can still read it well.</p>
<p>Third with the JSONHandler: one object per line. This is for machines. Programs such as Loki or Elasticsearch swallow it, and then you ask, &ldquo;All with reason = card declined, since midnight, sorted by user.&rdquo;</p>
<p>The message stays the same each time, &ldquo;order failed&rdquo;. Whatever changes is in the boxes. This is the most important rule. If you write <code>"order " + id + " failed"</code>, then there are a million different messages, and nobody can count them any longer.</p>
<h3>What else can be seen</h3>
<p>The debug line with &ldquo;cart details&rdquo; does not appear. It is below the level, more on this in a moment. And in the last one there is <code>"!BADKEY":"lonely"</code>. Somebody has written a name and forgotten the value. slog does not crash. It writes it in a way that one notices.</p>
{table(['Level', 'Number', 'Use it for'], [
    ['<code>slog.LevelDebug</code>', '-4', 'Details for chasing a bug, usually off in production'],
    ['<code>slog.LevelInfo</code>', '0', 'Normal events: server started, order placed'],
    ['<code>slog.LevelWarn</code>', '4', 'Something odd that did not break: a slow query, a retry'],
    ['<code>slog.LevelError</code>', '8', 'Something failed and needs a person to look']])}
<h3>The four levels</h3>
<p>Debug: &ldquo;I am now looking in drawer 3.&rdquo; Info: &ldquo;Shop opened.&rdquo; Warn: &ldquo;The coffee machine is dripping.&rdquo; Error: &ldquo;It is burning.&rdquo; Nobody wants to be woken at night because the shop has opened. And everybody wants to be woken when it is burning.</p>
<p>One question helps you to decide: is somebody supposed to do something? If yes, Error. If nobody has to do anything, then it is not an Error, even if it looks unpleasant. A customer who has mistyped their password is an Info. A system in which 400 &ldquo;errors&rdquo; stand every day is a system in which nobody looks any more.</p>
{gomodule('vet', {'go.mod': 'module example.com/demo\n\ngo 1.27\n', 'main.go': """
package main

import "log/slog"

func main() {
	slog.Info("order placed", "order", 1042, "user")
	slog.Warn("low stock", 12, "items")
}
"""}, cmd=(('go', 'vet', '.'),), notes={'main.go': {6: 'The value for "user" is missing.', 7: 'A number where a key should be.'}}, title='go vet catches broken key value pairs', want_error=True)}
<p>The compiler does not notice a missing value, since it only sees a list of things. <code>go vet</code> does. Two reports here, one for the missing value and one for the number in the place of a name. This is one more reason for letting it run each time.</p>
<h3>What a line needs so that it can be found</h3>
<p>Imagine the night shift. Somebody rings, &ldquo;Asha cannot pay.&rdquo; You type in user = asha and see everything. Then reason. Then at what time it started. Then whether other users have the same thing. Four questions in one minute.</p>
<p>For this to work, everybody has to use the same names. If one writes <code>user</code>, the next <code>user_id</code>, and the third <code>customer</code>, then you find a third. Agree on a short list, one page: request_id, user, path, status, ms. Write it as constants in one file. This is more boring than any new tool and has more effect.</p>
<p>And units belong in the name, <code>ms=2300</code> or <code>duration_ms</code>. <code>time=2300</code> could be anything. Somebody will have to guess, and it will be at night.</p>
''', kw=['log/slog', 'structured logging', 'Go 1.21', 'TextHandler', 'JSONHandler', 'log levels', 'key value pairs', 'go vet', '!BADKEY'])

K.lesson('levels', 'Levels and handlers', f'''
<h3>The volume control</h3>
<p>A radio station sends all the time. How much of it you hear is decided by the knob. If you want peace, you turn it down. If you are looking for something, then you turn it up.</p>
<p>Each log call has a level, and the handler has a threshold. Whatever is below it does not get through.</p>
{viz('goslevel')}
<h3>Turning the knob</h3>
<p>In the animation there are four calls, one per level. The threshold is Info. The debug line falls through, the other three come out as JSON. Now set it to Debug: all four. To Error: only one, &ldquo;payment failed&rdquo;.</p>
<p>Change the text of the calls. Write one of your own, <code>WARN disk nearly full percent=91</code>. And switch over between Text and JSON. The content is the same, only the clothes are different.</p>
<h3>What a dropped line costs</h3>
<p>Almost nothing. The question &ldquo;Is the knob far enough up?&rdquo; comes at the very beginning, before anything is put together. A few billionths of a second. So you can leave your debug lines in the code. Nobody has to take them out before the release.</p>
<p>There is one trap. <code>log.Debug("cart", "content", expensiveSummary(cart))</code>. What stands in the brackets is worked out by Go before it calls Debug. So the expensive function runs, and then the result is thrown away. In such a case ask first, <code>if log.Enabled(ctx, slog.LevelDebug)</code>.</p>
<h3>Turning it up while it is running</h3>
<p>At three o&rsquo;clock at night something is odd. You want to see the debug lines. If you had to restart the program for this, then perhaps the fault would be gone, and you would learn nothing. With a <code>LevelVar</code> one can turn the knob while it is running. Through a small page that only you may open. Ten minutes on Debug, then back again. If one forgets the turning back, then the disk is full in the morning. This also happens.</p>
<h3>One control per part</h3>
<p>In a larger program one often wants only one part to be loud. The payment on Debug, everything else on Info. One gives each part a logger of its own with a <code>LevelVar</code> of its own. Three or four are enough. With forty nobody can find the right knob any more.</p>
<p>Another way is to turn it up for one person only. If in the request there is a certain mark, which only you can set, then your handler lets everything through for this one request. So you see everything about a single case, while the 200 others per second are as quiet as before. The next lesson but one shows where one builds in such a thing.</p>
''', kw=['slog levels', 'HandlerOptions', 'Level', 'LevelVar', 'Enabled', 'debug logs'])

K.lesson('attrs', 'Context fields, groups and hiding secrets', f'''
<h3>The stamp at the top of each page</h3>
<p>In a hospital file the name of the patient stands at the top of each page. Nobody writes it anew each time by hand. There is a stamp or a sticker. If a page falls out, one knows where it belongs.</p>
<p>In a request, twenty lines are written by ten functions. All of them belong to the same customer. If each one had to write down the number of the request itself, then one would forget it.</p>
{gorun('attrs', """
package main

import (
	"log/slog"
	"os"
)

type Card struct {
	Number string
	Holder string
}

// LogValue decides how a Card looks in logs, so the full number never leaks
func (c Card) LogValue() slog.Value {
	return slog.GroupValue(
		slog.String("last4", c.Number[len(c.Number)-4:]),
		slog.String("holder", c.Holder),
	)
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{
		ReplaceAttr: func(groups []string, a slog.Attr) slog.Attr {
			if a.Key == slog.TimeKey && len(groups) == 0 {
				return slog.Attr{}
			}
			return a
		},
	}))

	reqLog := log.With("request_id", "r-7f3a", "user", "asha")
	reqLog.Info("cart loaded", "items", 3)

	reqLog.Info("paying", "card", Card{Number: "4111111111111111", Holder: "Asha Rao"})

	reqLog.Info("shipped", slog.Group("address", "city", "Pune", "pin", "411001"))

	payLog := reqLog.WithGroup("payment")
	payLog.Info("charged", "amount", 499, "currency", "INR")
}
""", {14: 'LogValuer: the type decides how it looks in logs.', 16: 'Only the last four digits ever reach the log.', 31: 'With returns a logger that adds these fields to every record.', 34: 'The full card number is passed in, but LogValue hides it.', 36: 'Group nests related fields together.', 38: 'WithGroup puts every later field under one name.'}, title='With, groups and a LogValuer that masks card numbers')}
<h3>Going through the four lines</h3>
<p><code>log.With("request_id", "r-7f3a", "user", "asha")</code> gives you a new logger, with a stamp. Everything that you write with it carries both fields. In the output they stand in each line, although in the code they appear only once.</p>
<p>&ldquo;cart loaded&rdquo; with 3 items. Then &ldquo;paying&rdquo;. Here a whole card is handed over, with all 16 digits. In the output there is only <code>"last4":"1111"</code>. How? The type Card has a method <code>LogValue</code>, and in it stands what may be seen of it in a log. slog asks each value, &ldquo;Do you have an opinion on how you want to appear here?&rdquo; It is again the notice from the chapter on interfaces.</p>
<p>This is a much better protection than a rule &ldquo;Please do not log card numbers&rdquo;. The rule has to be observed by 30 people each day. The method was written once.</p>
<p>Then the address, as a group with town and postcode. And <code>WithGroup("payment")</code>, after which everything stands under one common name. This helps if two packages both call something &ldquo;id&rdquo;.</p>
{note('India\'s data protection law of 2023 and card rules such as PCI DSS treat logs like any other stored data. A full card number or Aadhaar number in a log file is a leak, even if nobody meant to keep it.', 'warn')}
<h3>What never belongs in it</h3>
<p>Passwords, whole card numbers, keys, tokens with which one can log in. What somebody has typed into a form for a doctor. Logs are copied, sent on to a service, and kept for months. More people can read them than the database. Imagine that the line hangs in the canteen. If that would be unpleasant for somebody, then it does not belong there.</p>
<h3>Which stamp when</h3>
<p><code>With</code> for what applies to the whole request: number, user, path. Attributes in the line for what applies to this one moment: how many, how long, which one. If you attach everything to the stamp, then each line becomes as long as a novel, and you pay for it by the gigabyte.</p>
<p>There are also things that belong to the whole program: the name of the service, the version, the name of the computer. These one attaches once in main. When on Thursday after a release the errors go up, you group by version, and in ten seconds you see that only the new one has them. Whoever has forgotten the version will look at the graph and make guesses.</p>
''', kw=['Logger.With', 'slog.Group', 'WithGroup', 'LogValuer', 'LogValue', 'masking secrets', 'PII in logs', 'request id'])

K.lesson('handler', 'Custom handlers, context and many outputs', f'''
<h3>The post room</h3>
<p>In a company all letters go through the post room. Somebody there puts on a stamp, sorts, and decides: this one to the archive, this one to the boss, this one to both. The people who write the letters know nothing about it.</p>
<p>A handler is the post room. slog brings two along, for text and for JSON. And one can put one of one&rsquo;s own in front.</p>
{gorun('handler', """
package main

import (
	"context"
	"log/slog"
	"os"
)

type ctxKey struct{}

// RequestID is a Handler that wraps another one and adds the request id it finds in the context
type RequestID struct{ slog.Handler }

func (h RequestID) Handle(ctx context.Context, r slog.Record) error {
	if id, ok := ctx.Value(ctxKey{}).(string); ok {
		r.AddAttrs(slog.String("request_id", id))
	}
	return h.Handler.Handle(ctx, r)
}

func (h RequestID) WithAttrs(as []slog.Attr) slog.Handler { return RequestID{h.Handler.WithAttrs(as)} }
func (h RequestID) WithGroup(name string) slog.Handler  { return RequestID{h.Handler.WithGroup(name)} }

func noTime(groups []string, a slog.Attr) slog.Attr {
	if a.Key == slog.TimeKey && len(groups) == 0 {
		return slog.Attr{}
	}
	return a
}

func main() {
	level := new(slog.LevelVar) // Info by default, can change while the program runs
	opts := &slog.HandlerOptions{Level: level, ReplaceAttr: noTime}

	screen := slog.NewTextHandler(os.Stdout, opts)
	errorsOnly := slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelError, ReplaceAttr: noTime})
	log := slog.New(RequestID{slog.NewMultiHandler(screen, errorsOnly)}) // NewMultiHandler: Go 1.26

	ctx := context.WithValue(context.Background(), ctxKey{}, "r-91c2")
	log.InfoContext(ctx, "search", "q", "running shoes")
	log.DebugContext(ctx, "cache miss", "key", "shoes:p1")

	level.Set(slog.LevelDebug) // for example after an admin call to /debug/loglevel
	log.DebugContext(ctx, "cache miss", "key", "shoes:p1")
	log.ErrorContext(ctx, "search backend timeout", "after_ms", 800)

	quiet := slog.New(slog.DiscardHandler) // Go 1.24: a logger for tests that prints nothing
	quiet.Error("never shown")
}
""", {12: 'A custom Handler that wraps another one.', 15: 'Read the request id that middleware put in the context.', 16: 'Add it to the record, then pass the record on.', 32: 'A LevelVar can change while the program runs.', 37: 'NewMultiHandler (Go 1.26) sends each record to several handlers.', 41: 'Not written yet: the level is still Info.', 43: 'Turn on debug logs without a restart.', 45: 'Errors go to both handlers: text for people, JSON for the error store.', 47: 'DiscardHandler (Go 1.24) drops everything, handy in tests.'}, title='A request id handler, a LevelVar and a MultiHandler')}
<h3>A stamp from the context</h3>
<p>The type <code>RequestID</code> contains another handler. If a letter comes in, it looks in the context for whether there is a number. If so, it stamps it and passes the letter on. Compare the calls: <code>log.InfoContext(ctx, "search", ...)</code>. The number is not mentioned there. In the output it stands in each line, <code>request_id=r-91c2</code>.</p>
<p>So with a single small type, all the log lines of the whole program got their number, and nobody had to change a line, except for handing over the ctx.</p>
<h3>Turned up in the middle of it</h3>
<p>The first debug line does not appear. Then <code>level.Set(slog.LevelDebug)</code>. The second one, precisely the same, appears. The knob was turned while it was running.</p>
<p>The last one is an error, and it comes twice. Once as text and once as JSON. The <code>MultiHandler</code>, new since Go 1.26, sends each letter to several. Text for the person in front of the screen. And for the second one the threshold is set to Error, so it only gets the bad ones. In real life this would be the system that rings somebody up.</p>
<p>And &ldquo;never shown&rdquo; really is not shown. The DiscardHandler throws everything away. This is pleasant in tests, in which otherwise 5,000 lines would run past.</p>
{steps('Logging habits for real services', ['Create one logger in main and pass it down, or set it with slog.SetDefault.', 'Use JSON in production and text on your laptop.', 'Add request ids with With or a context handler.', 'Never log secrets. Give sensitive types a LogValue method.', 'Log errors once, where they are handled, not at every return.', 'Use LogAttrs or typed attributes on hot paths, and check Enabled before expensive work.', 'Test custom handlers with testing/slogtest.'])}
<h3>Report once</h3>
<p>One of the habits deserves a second look. An error is reported where somebody deals with it, and only there. If each floor writes it down and passes it on, then the same fault stands there five times, and at night somebody counts five faults. The lower floors add their words with <code>%w</code>. The uppermost one writes a single line, with the whole chain in it.</p>
{see('golang', 'go-docker', 'Logs in containers', 'The Docker and cloud chapter shows JSON logs going to standard output for the platform to collect.')}
<h3>Testing that nothing leaks out</h3>
<p>You can give a handler a <code>bytes.Buffer</code> to write into instead of the screen. Then you have everything that was logged as text in your test. Hand over a card with the number 4111111111111111, let the payment run, and look whether these 16 digits appear anywhere in the buffer. If they do, the test is red.</p>
<p>This is one of the tests with the best relation between effort and benefit that exist. Ten lines. It catches the colleague who adds a quick debug line in a hurry in eight months. And it catches you.</p>
<p>For your own handlers there is <code>testing/slogtest</code>. It checks the unwritten rules, for example that an empty group is not written and that <code>With</code> does not change the old logger. Whoever writes a handler nearly always forgets one of these.</p>
''', kw=['slog.Handler', 'custom handler', 'InfoContext', 'context', 'NewMultiHandler', 'Go 1.26', 'DiscardHandler', 'Go 1.24', 'slog.SetDefault', 'testing/slogtest', 'LogAttrs'])

K.lesson('ladder', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>slog.Info with key value pairs. Text and JSON handlers.</p>',
        '<p>Levels, HandlerOptions, With for request fields, groups.</p>',
        '<p>LogValuer for secrets, LevelVar, context aware handlers, MultiHandler.</p>',
        '<p>Write fast custom handlers, test them with slogtest, connect slog to OpenTelemetry traces and log sampling at scale.</p>')}
{grow('Write records.', 'Add context.', 'Run logging at scale.')}
<h3>Calculating how much it will be</h3>
<p>A service answers 200 requests per second. For each one it writes 5 lines with 300 bytes each. This is 300 kilobytes per second, 26 gigabytes per day, and nearly 800 in a month. Services that store logs often charge about half a dollar per gigabyte for taking it in. So 400 dollars per month, for lines of which hardly one in a million is ever read.</p>
<p>With one line per request instead of five, in which everything important stands, it is a fifth. &ldquo;Request finished, path, status, duration, user, number of database queries.&rdquo; One line with twelve boxes is worth more than five with two each, because one can ask it questions that connect both. &ldquo;Which paths with more than ten queries took longer than a second?&rdquo; With five separate lines you cannot ask this at all.</p>
<h3>A second example: the ferry log of Captain Papadakis</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Between Crete and the small islands to the south runs the ferry of Captain Eleni Papadakis. By law a log book has to be kept. Her predecessor had written in it like a novelist. &ldquo;The sea was in a bad mood today and so was the engineer.&rdquo; It reads beautifully. When the insurance company wanted to know on how many days in March there had been more than wind force 7, somebody sat over it for two days.</p>
<p>Eleni has a page printed with columns. Time, position, wind, swell, passengers, remarks. &ldquo;And where do I write about the mood?&rdquo; asks the engineer. &ldquo;Under remarks,&rdquo; she says. &ldquo;But the wind goes under wind.&rdquo;</p>
<p>On top of each page the number of the crossing is stamped before setting off. When in autumn a gust of wind carried eleven pages across the deck, they were in order again after five minutes.</p>
<p>There are four colours. In grey she writes what only interests the engineer, oil pressure every quarter of an hour. In blue the normal things. In yellow, &ldquo;bilge pump runs a bit louder.&rdquo; In red, &ldquo;Man overboard.&rdquo; Her first officer liked red. &ldquo;Passenger complains about coffee&rdquo;, red. &ldquo;Rubbish bin full&rdquo;, red. After two weeks nobody looked up any more when he reached for the red pen. She took it away from him. &ldquo;Red means that somebody has to run,&rdquo; she says. &ldquo;Are you running because of the coffee?&rdquo;</p>
<p>Normally the grey lines stay in a separate little book in the engine room. When the engine coughs, she calls down, &ldquo;From now on everything up to me!&rdquo; and for an hour each value is called up the stairs. Then she calls down that it is enough. Once she forgot. On the next day she had 96 oil pressures in the log book, and between them, nearly overlooked, a request from the harbour master.</p>
<p>For a doctor who was on board there was once a passenger with a heart problem. The first officer wrote the name and the illness into the log. Eleni pasted over it. &ldquo;In this book people read who have to do with ships. Harbour, insurance, coastguard. &rsquo;Medical help, passenger, 14.20&rsquo; is enough. If the doctor needs more, he has his own papers.&rdquo;</p>
<p>At the end of the crossing each red line is copied onto a slip, and the slip goes to the company by radio. Only the red ones. The book stays on board. &ldquo;They used to want the whole book each evening,&rdquo; she says. &ldquo;Then something happened, and it was on page 40, and they had stopped at page 3.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;I log as much as possible, then I will have it when I need it.&rdquo; What one has then is a haystack. On the night on which you need it, you will be sitting in front of 26 gigabytes. Think of it from the end. Which three questions will I ask when somebody rings up and says, &ldquo;It is not working for me&rdquo;? Who was it, what did they want, what came out, and how long did it take? If your lines can answer this, it is enough. Everything else is Debug.</p>
{task('order', 'e', 'Log an order as JSON', '<p>Create a JSON logger on standard output without the time field and log the message <code>order placed</code> with <code>id</code> 7 and <code>city</code> Pune. It must print the line shown.</p>', """
package main

import (
	"log/slog"
	"os"
)

func noTime(groups []string, a slog.Attr) slog.Attr {
	if a.Key == slog.TimeKey && len(groups) == 0 {
		return slog.Attr{}
	}
	return a
}

func main() {
	_ = os.Stdout
	_ = noTime
}
""", """
package main

import (
	"log/slog"
	"os"
)

func noTime(groups []string, a slog.Attr) slog.Attr {
	if a.Key == slog.TimeKey && len(groups) == 0 {
		return slog.Attr{}
	}
	return a
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{ReplaceAttr: noTime}))
	log.Info("order placed", "id", 7, "city", "Pune")
}
""", '{"level":"INFO","msg":"order placed","id":7,"city":"Pune"}\n', 'slog.New(slog.NewJSONHandler(os.Stdout, opts)), then Info with the message and the pairs.')}
''', kw=['beginner', 'expert', 'JSON logger'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the last message that somebody sent you about something that is broken. &ldquo;The internet is not working again.&rdquo; Rewrite it with boxes: level, message, and at least four fields. Then ask yourself which of the fields would have saved you a question.</p>
<p>And decide for each: Debug, Info, Warn or Error. A customer has mistyped their password. The database has been unreachable for a minute. A query took 3 seconds instead of 0.1. The function is now beginning with row 17. The answers are Info, Error, Warn, Debug.</p>
{recap([
    '<b>slog</b> (Go 1.21) writes records: level, message, key value pairs. Text for people, JSON for machines.',
    '<b>Levels</b>: Debug -4, Info 0, Warn 4, Error 8. LevelVar changes the level while running.',
    '<b>Context fields</b>: With, Group, WithGroup. Request ids with a context handler.',
    '<b>Secrets</b>: LogValue masks sensitive types everywhere. Never log passwords or card numbers.',
    '<b>New helpers</b>: DiscardHandler (Go 1.24), NewMultiHandler (Go 1.26). go vet checks key value pairs.'],
    'Building real systems 1.1: HTTP servers.')}
''', kw=['summary'])

K.quiz('e', 'Which Go version added log/slog?', ['1.18', '1.21', '1.24', '1.26'], 1, 'Go 1.21.', 'August 2023.')
K.quiz('e', 'What is the default level of a new slog handler?', ['Debug', 'Info', 'Warn', 'Error'], 1, 'Info.', 'Debug records are dropped.')
K.quiz('e', 'Which handler writes one JSON object per line?', ['TextHandler', 'JSONHandler', 'log.Println', 'fmt.Println'], 1, 'JSON.', 'Easy for log systems to search.')
K.quiz('m', 'What does logger.With("request_id", id) return?', ['Nothing', 'A new logger that adds the field to every record', 'A string', 'A context'], 1, 'A child logger.', 'The parent is not changed.')
K.quiz('m', 'slog.Info("x", "user") has no value for user. What appears?', ['An error', '!BADKEY', 'user=nil', 'It panics'], 1, 'Odd pairs.', 'go vet reports it before you run.')
K.quiz('m', 'How do you stop a Card type from ever logging its full number?', ['Never log it', 'Implement LogValue on Card', 'Use Debug level', 'Use TextHandler'], 1, 'LogValuer.', 'Every handler asks the type how to show itself.')
K.quiz('m', 'What lets you turn on debug logs without a restart?', ['Rebuild', 'A slog.LevelVar in HandlerOptions', 'An environment variable read once', 'log.SetFlags'], 1, 'LevelVar.', 'Call Set from an admin endpoint.')
K.quiz('h', 'Which function sends every record to several handlers?', ['slog.Tee', 'slog.NewMultiHandler', 'io.MultiWriter only', 'slog.Fanout'], 1, 'Go 1.26.', 'It calls each enabled handler.')
K.quiz('h', 'Why are Debug calls cheap when the level is Info?', ['They are not', 'The handler says not Enabled, so the record is never built or formatted', 'Go removes them at compile time', 'They run in a goroutine'], 1, 'Enabled check.', 'Arguments are still evaluated, so avoid expensive ones.')
K.quiz('h', 'Which package tests that a custom handler follows the rules?', ['testing/quick', 'testing/slogtest', 'log/slogcheck', 'go vet'], 1, 'slogtest.', 'It runs a set of standard checks.')
K.quiz('x', 'Interview: logs cost too much at 50,000 requests a second. What do you do?', ['Delete logging', 'Raise the level, sample repeated records, drop noisy fields, and keep errors', 'Log to a file', 'Use fmt'], 1, 'Reduce volume.', 'Sampling keeps the shape without every line.')

K.calc('e', 'Levels are Debug -4, Info 0, Warn 4, Error 8. With the handler at Warn, how many of the four levels are written?', '2', 'Count levels at least 4.', ['Warn is 4, Error is 8.', 'Debug and Info are below 4.', eq('2 levels')], check=2)
K.calc('e', 'A request writes 6 log lines and each repeats a 20 byte request id. Bytes of request id per request?', '120', 'Multiply.', ['Each line carries the id once.', 'There are 6 lines.', eq('6 &times; 20 = 120 bytes')], check=120)
K.calc('m', 'A service writes 300 bytes per line, 10 lines per request, 1,000 requests a second. MB per second? (1 MB = 1,000,000 bytes)', '3', 'Multiply then divide.', ['300 &times; 10 = 3,000 bytes per request.', '3,000 &times; 1,000 = 3,000,000 bytes.', eq('3 MB per second')], check=3)
K.calc('m', 'At 3 MB a second, how many GB are written in one day? (86,400 seconds, 1 GB = 1,000 MB)', '259.2', 'Multiply then divide.', ['3 &times; 86,400 = 259,200 MB.', 'Divide by 1,000.', eq('259.2 GB a day')], check=259.2)
K.calc('h', 'Turning off Debug removes 7 of the 10 lines per request. New MB per second from the last example?', '0.9', 'Keep 3 of 10.', ['3 MB per second before.', '3 of 10 lines remain, which is 30 percent.', eq('3 &times; 0.3 = 0.9 MB per second')], check=0.9)
K.calc('h', 'A card number 4111111111111111 is masked to its last 4 digits. How many digits are hidden?', '12', '16 minus 4.', ['A card number here has 16 digits.', 'Only 4 are logged.', eq('16 &minus; 4 = 12')], check=12)

K.must('Start', 'slog.New(slog.NewJSONHandler(os.Stdout, opts)), slog.SetDefault(l), slog.Info("msg", "k", v).')
K.must('Options', 'HandlerOptions{Level: lv, AddSource: true, ReplaceAttr: f}. LevelVar for runtime changes.')
K.must('Fields', 'l.With("k", v), slog.Group("g", ...), l.WithGroup("g"), slog.Int, slog.String, slog.Any.')
K.must('Safety', 'Implement LogValue() slog.Value on sensitive types. Never log secrets.')
K.must('Handlers', 'Wrap a Handler and override Handle, WithAttrs, WithGroup. NewMultiHandler (1.26), DiscardHandler (1.24), testing/slogtest.')

T = K.topic(
    slug='go-slog', topic='go-slog', step=(3, 'Tools', 'go-s3', 'Vet, fix, lint, profile, scan and debug.', 'Advanced'),
    title='Structured logging with log/slog', short='Logging with slog', badge='3.2', minutes=40,
    lead='Write logs that machines can search: levels, key value pairs, text and JSON handlers, request fields with With and groups, masking secrets with LogValue, changing the level while running, and custom and multi handlers.',
    desc='Go log/slog structured logging: Logger, TextHandler, JSONHandler, levels Debug Info Warn Error, HandlerOptions, ReplaceAttr, LevelVar, With, Group, WithGroup, LogValuer for masking secrets, context aware custom handlers, NewMultiHandler (Go 1.26), DiscardHandler (Go 1.24), go vet slog checks, testing/slogtest.',
    summary='Structured records, levels, request fields, masked secrets, custom handlers and many outputs with log/slog.',
    keywords=['log/slog', 'structured logging', 'JSONHandler', 'LevelVar', 'LogValuer'],
    recap='<p>Log records, not sentences. Pick levels with care, add request fields once, mask secrets with LogValue, and send JSON to your log system.</p>',
    added='2026-12-15')
