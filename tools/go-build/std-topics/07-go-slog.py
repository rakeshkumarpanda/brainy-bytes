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
{talk('Imagine a hospital where every nurse writes notes as free sentences. Finding every patient with a fever above 102 means reading every page. If each note is a form with fixed boxes, a computer can search it in a second. Logs are the same. The old log package writes sentences. The log slash slog package, added in Go 1.21, writes records: a level, a message, and key value pairs. A TextHandler shows them as key equals value for people, and a JSONHandler writes one JSON object per line for log systems such as Loki, Elasticsearch or CloudWatch.')}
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
{table(['Level', 'Number', 'Use it for'], [
    ['<code>slog.LevelDebug</code>', '-4', 'Details for chasing a bug, usually off in production'],
    ['<code>slog.LevelInfo</code>', '0', 'Normal events: server started, order placed'],
    ['<code>slog.LevelWarn</code>', '4', 'Something odd that did not break: a slow query, a retry'],
    ['<code>slog.LevelError</code>', '8', 'Something failed and needs a person to look']])}
{gomodule('vet', {'go.mod': 'module example.com/demo\n\ngo 1.27\n', 'main.go': """
package main

import "log/slog"

func main() {
	slog.Info("order placed", "order", 1042, "user")
	slog.Warn("low stock", 12, "items")
}
"""}, cmd=(('go', 'vet', '.'),), notes={'main.go': {6: 'The value for "user" is missing.', 7: 'A number where a key should be.'}}, title='go vet catches broken key value pairs', want_error=True)}
''', kw=['log/slog', 'structured logging', 'Go 1.21', 'TextHandler', 'JSONHandler', 'log levels', 'key value pairs', 'go vet', '!BADKEY'])

K.lesson('levels', 'Levels and handlers', f'''
{talk('Every record has a level, and every handler has a minimum level. Records below it are dropped before any formatting work happens, so debug calls cost almost nothing when debug is off. Step through the animation: change the handler level and watch which calls reach the output. In real services the level often comes from an environment variable, and a LevelVar lets an admin turn on debug logs for a few minutes during an incident without restarting anything.')}
{viz('goslevel')}
''', kw=['slog levels', 'HandlerOptions', 'Level', 'LevelVar', 'Enabled', 'debug logs'])

K.lesson('attrs', 'Context fields, groups and hiding secrets', f'''
{talk('Most log lines in a web request share the same facts: the request id, the user, the route. Instead of repeating them, call With once and get a logger that adds them to every record. Group and WithGroup nest related fields, like an address with city and pin code. Logs are read by many people and kept for months, so they must never contain passwords, card numbers or tokens. A type can implement LogValue to decide how it appears in logs, so a card always shows only its last four digits, wherever someone logs it.')}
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
{note('India\'s data protection law of 2023 and card rules such as PCI DSS treat logs like any other stored data. A full card number or Aadhaar number in a log file is a leak, even if nobody meant to keep it.', 'warn')}
''', kw=['Logger.With', 'slog.Group', 'WithGroup', 'LogValuer', 'LogValue', 'masking secrets', 'PII in logs', 'request id'])

K.lesson('handler', 'Custom handlers, context and many outputs', f'''
{talk('A Handler is the part that decides what happens to a record: format it, filter it, send it somewhere. You can wrap a handler to add behaviour. The example adds the request id that middleware stored in the context, so every log line of one request can be found together. Go 1.26 added NewMultiHandler, which sends each record to several handlers: readable text for the terminal and JSON errors for the alerting system. Go 1.24 added DiscardHandler for tests that should stay quiet.')}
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
{steps('Logging habits for real services', ['Create one logger in main and pass it down, or set it with slog.SetDefault.', 'Use JSON in production and text on your laptop.', 'Add request ids with With or a context handler.', 'Never log secrets. Give sensitive types a LogValue method.', 'Log errors once, where they are handled, not at every return.', 'Use LogAttrs or typed attributes on hot paths, and check Enabled before expensive work.', 'Test custom handlers with testing/slogtest.'])}
{see('golang', 'go-docker', 'Logs in containers', 'The Docker and cloud chapter shows JSON logs going to standard output for the platform to collect.')}
''', kw=['slog.Handler', 'custom handler', 'InfoContext', 'context', 'NewMultiHandler', 'Go 1.26', 'DiscardHandler', 'Go 1.24', 'slog.SetDefault', 'testing/slogtest', 'LogAttrs'])

K.lesson('ladder', 'From beginner to expert', f'''
{ladder('<p>slog.Info with key value pairs. Text and JSON handlers.</p>',
        '<p>Levels, HandlerOptions, With for request fields, groups.</p>',
        '<p>LogValuer for secrets, LevelVar, context aware handlers, MultiHandler.</p>',
        '<p>Write fast custom handlers, test them with slogtest, connect slog to OpenTelemetry traces and log sampling at scale.</p>')}
{grow('Write records.', 'Add context.', 'Run logging at scale.')}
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
