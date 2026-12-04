# Concurrency 2.2: context. Checked against the context package docs (Background, TODO, WithCancel, WithTimeout,
# WithDeadline, WithValue, WithCancelCause and Cause added in Go 1.20, AfterFunc, WithoutCancel, WithDeadlineCause and
# WithTimeoutCause added in Go 1.21, the rule that the cancel function must be called), the Go blog "Go Concurrency
# Patterns: Context", net/http (Request.Context) and database/sql (QueryContext).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-context')
K = Kit()

K.lesson('why', 'Why context exists', f'''
{talk('Imagine you order food on an app, then cancel the order. The kitchen should stop cooking, the rider should not be sent, and the payment should not go through. In a server, one request often starts many pieces of work: database queries, calls to other services, goroutines. A context carries the message stop now down to all of them, along with a deadline, so a cancelled or slow request does not keep using resources nobody needs.')}
{viz('goctx')}
{table(['Function', 'Gives you'], [
    ['<code>context.Background()</code>', 'The empty root context, in main and tests'],
    ['<code>context.TODO()</code>', 'A placeholder while you are not sure which context to use'],
    ['<code>context.WithCancel(parent)</code>', 'A child plus a cancel function'],
    ['<code>context.WithTimeout(parent, d)</code>', 'A child that cancels itself after d'],
    ['<code>context.WithDeadline(parent, t)</code>', 'A child that cancels itself at time t'],
    ['<code>context.WithCancelCause(parent)</code> (Go 1.20)', 'Cancel with a reason, read with context.Cause'],
    ['<code>context.WithValue(parent, key, v)</code>', 'Attach request scoped data, such as a request ID'],
    ['<code>context.AfterFunc(ctx, f)</code> (Go 1.21)', 'Run f when ctx is done']])}
''', kw=['context', 'cancellation', 'deadline', 'request scoped', 'context.Background'])

K.lesson('cancel', 'Cancel and deadlines in code', f'''
{talk('A function that may take a while should accept a context as its first parameter, named ctx by convention. Inside, it watches ctx dot Done, a channel that closes when the work should stop, usually in a select next to its real work. When Done closes, ctx dot Err tells you why: context dot Canceled if someone called cancel, or context dot DeadlineExceeded if time ran out. And always call the cancel function, normally with defer, so the context is cleaned up.')}
{gorun('timeout', """
package main

import (
	"context"
	"errors"
	"fmt"
	"time"
)

func download(ctx context.Context, parts int) (int, error) {
	done := 0
	for range parts {
		select {
		case <-time.After(10 * time.Millisecond):
			done++
		case <-ctx.Done():
			return done, ctx.Err()
		}
	}
	return done, nil
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 35*time.Millisecond)
	defer cancel()

	n, err := download(ctx, 10)
	fmt.Println("parts:", n >= 2 && n <= 4, "error:", err)
	fmt.Println(errors.Is(err, context.DeadlineExceeded))

	ctx2, cancel2 := context.WithCancel(context.Background())
	cancel2()
	_, err = download(ctx2, 10)
	fmt.Println(err)
}
""", {10: 'ctx comes first. Each part takes 10 ms.',
      16: 'Done closes when the deadline passes or cancel is called.',
      17: 'Stop and say why.',
      23: 'The whole download gets 35 ms.',
      24: 'Always call cancel. defer is the easy way.',
      27: 'About 3 parts finish, then the deadline stops it.',
      31: 'Cancelled before starting, so it returns context.Canceled at once.'})}
{note('Never store a context inside a struct and never pass nil. Pass ctx as the first argument through every call that does I/O or might take a while.', 'warn')}
''', kw=['ctx.Done', 'ctx.Err', 'context.Canceled', 'DeadlineExceeded', 'WithTimeout', 'defer cancel'])

K.lesson('tree', 'The context tree', f'''
{talk('Contexts form a family tree. Each With function makes a child of a parent. Cancelling a parent cancels all of its children and grandchildren, but cancelling a child never touches its parent or its brothers and sisters. A child can have a shorter deadline than its parent but never a longer one: the earliest deadline wins. In a web server, the parent is the request context, which net http cancels by itself when the user goes away.')}
{gorun('tree', """
package main

import (
	"context"
	"errors"
	"fmt"
)

func main() {
	root, stopAll := context.WithCancel(context.Background())
	db, stopDB := context.WithCancel(root)
	cache, stopCache := context.WithCancelCause(root)
	defer stopDB()

	stopCache(errors.New("cache server is down"))
	fmt.Println("cache:", cache.Err(), "|", context.Cause(cache))
	fmt.Println("db still fine:", db.Err() == nil, "root fine:", root.Err() == nil)

	stopAll()
	fmt.Println("after root cancel, db:", db.Err())
}
""", {10: 'The root of this small tree.',
      11: 'Two children of root.',
      12: 'Go 1.20: a cancel function that records a reason.',
      15: 'Cancel only the cache branch, with a cause.',
      16: 'Err says Canceled, Cause says why.',
      17: 'Siblings and parents are not touched.',
      19: 'Cancelling the parent reaches every child.'})}
''', kw=['context tree', 'parent context', 'child context', 'WithCancelCause', 'context.Cause', 'propagation'])

K.lesson('values', 'Values and the rules of context', f'''
{talk('A context can also carry a few values that belong to one request, such as a request ID for logs or the signed in user. Use your own unexported key type so packages cannot clash. Values are not a place for options or dependencies like a database handle, those belong in normal parameters or struct fields. Here are the rules the Go team gives in the package documentation.')}
{gorun('values', """
package main

import (
	"context"
	"fmt"
)

type ctxKey string

const requestID ctxKey = "requestID"

func logLine(ctx context.Context, msg string) {
	id, _ := ctx.Value(requestID).(string)
	fmt.Printf("[%s] %s\\n", id, msg)
}

func main() {
	ctx := context.WithValue(context.Background(), requestID, "req-42")
	logLine(ctx, "order received")
	logLine(ctx, "payment ok")
}
""", {7: 'An unexported key type: no other package can make the same key.',
      12: 'Value returns any, so assert the type with comma ok.',
      17: 'Attach the ID once at the start of the request.'})}
{steps('The rules of context', ['Pass ctx as the first parameter, named ctx.', 'Never pass a nil context. Use context.TODO if unsure.', 'Always call the cancel function, usually with defer.', 'Use values only for request scoped data, with an unexported key type.', 'Do not store contexts in structs.', 'Check ctx.Done or pass ctx on to every slow call (HTTP, SQL, gRPC).'])}
''', kw=['context.WithValue', 'request ID', 'context key type', 'context rules', 'context.TODO'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Make a context with a timeout and pass it to a function.</p>',
        '<p>Watch ctx.Done in select, check ctx.Err, defer cancel, use r.Context() in handlers.</p>',
        '<p>Context trees, WithCancelCause, AfterFunc, WithoutCancel for work that must outlive a request.</p>',
        '<p>Designing libraries that respect cancellation everywhere, and propagating deadlines across services with gRPC and HTTP headers.</p>')}
{grow('Add timeouts.', 'Cancel trees of work.', 'Design cancellable APIs.')}
{task('stop', 'm', 'Stop a counter', '<p>The worker counts every 5 ms until its context is cancelled. Cancel it from main after about 22 ms and print whether it stopped with <code>context canceled</code>.</p>', """
package main

import (
	"context"
	"fmt"
	"time"
)

func worker(ctx context.Context, out chan<- error) {
	for {
		time.Sleep(5 * time.Millisecond)
	}
}

func main() {
	out := make(chan error, 1)
	go worker(context.Background(), out)
	fmt.Println("never stops")
}
""", """
package main

import (
	"context"
	"fmt"
	"time"
)

func worker(ctx context.Context, out chan<- error) {
	for {
		select {
		case <-ctx.Done():
			out <- ctx.Err()
			return
		case <-time.After(5 * time.Millisecond):
		}
	}
}

func main() {
	ctx, cancel := context.WithCancel(context.Background())
	out := make(chan error, 1)
	go worker(ctx, out)
	time.Sleep(22 * time.Millisecond)
	cancel()
	fmt.Println(<-out)
}
""", 'context canceled\n', 'select on ctx.Done() and a timer. cancel() in main, then read the error.')}
''', kw=['beginner', 'expert', 'stop a worker'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Context</b> carries cancellation, deadlines and request values down a call tree.',
    '<b>Create</b> with Background, then WithCancel, WithTimeout, WithDeadline, WithCancelCause. Always defer cancel.',
    '<b>Watch</b> ctx.Done() in select. ctx.Err() is Canceled or DeadlineExceeded. context.Cause gives the reason.',
    '<b>Tree rules</b>: cancel flows down, never up. The earliest deadline wins.',
    '<b>Values</b> only for request scoped data with unexported key types.'],
    'Concurrency 3.1: patterns.')}
''', kw=['summary'])

K.quiz('e', 'What is the first parameter of a function that accepts a context?', ['The last one', 'ctx context.Context', 'A pointer', 'Any order'], 1, 'Convention.', 'ctx comes first.')
K.quiz('e', 'What must you do with the cancel function?', ['Ignore it', 'Call it, usually with defer', 'Store it', 'Pass it to children'], 1, 'Release resources.', 'go vet warns when it is lost.')
K.quiz('e', 'Which channel closes when a context is done?', ['ctx.Err()', 'ctx.Done()', 'ctx.Value()', 'ctx.Deadline()'], 1, 'Done.', 'Use it in select.')
K.quiz('e', 'Which root context do you use in main?', ['nil', 'context.Background()', 'context.New()', 'http.Context'], 1, 'Root.', 'Background is the empty root.')
K.quiz('m', 'What does ctx.Err() return after a timeout?', ['nil', 'context.DeadlineExceeded', 'context.Canceled', 'io.EOF'], 1, 'Deadline.', 'Timeout means DeadlineExceeded.')
K.quiz('m', 'Cancelling a child context affects?', ['Its parent', 'Only itself and its own children', 'All contexts', 'Siblings'], 1, 'Downwards only.', 'Parents are never cancelled by children.')
K.quiz('m', 'Parent deadline 1 s, child WithTimeout 5 s. When does the child end?', ['5 s', '1 s', '6 s', 'Never'], 1, 'Earliest wins.', 'A child cannot outlive its parent deadline.')
K.quiz('m', 'Which Go 1.20 function lets you cancel with a reason?', ['WithReason', 'WithCancelCause', 'WithError', 'CancelWith'], 1, 'Cause.', 'Read it with context.Cause(ctx).')
K.quiz('h', 'Why use an unexported key type for WithValue?', ['Speed', 'So keys from different packages can never collide', 'Required by the compiler', 'To hide the value'], 1, 'No clashes.', 'Two packages using the string "id" would collide.')
K.quiz('h', 'Where should a database handle go?', ['context.WithValue', 'A struct field or parameter', 'A global only', 'ctx.Done'], 1, 'Not in context.', 'Context values are for request scoped data only.')
K.quiz('x', 'Interview: a user closes the browser during a slow request. How does the database query stop?', ['It does not', 'net/http cancels r.Context(), and QueryContext(ctx) aborts the query', 'The GC stops it', 'A panic'], 1, 'Propagation.', 'Pass r.Context() all the way down.')

K.calc('e', 'Each part takes 10 ms and the timeout is 35 ms. How many full parts finish?', '3', '35 / 10.', ['Parts finish at 10, 20, 30 ms.', 'The 4th would finish at 40.', eq('3 parts')], check=3)
K.calc('e', 'A worker ticks every 5 ms and is cancelled at 22 ms. How many ticks?', '4', '5, 10, 15, 20.', ['25 is after 22.', 'Four ticks fit.', eq('4')], check=4)
K.calc('m', 'Handler timeout 500 ms, query 800 ms, cache 100 ms. How many calls are cancelled?', '1', 'Only those still running at 500.', ['Cache done at 100.', 'Query still running at 500.', eq('1 cancelled')], check=1)
K.calc('m', 'Parent deadline in 300 ms, child WithTimeout 1 s. Child deadline in ms?', '300', 'Earliest.', ['min(300, 1000).', 'Parent wins.', eq('300 ms')], check=300)
K.calc('h', '1000 requests per second, each holds a DB connection 200 ms longer than needed because ctx is not passed. Extra connections busy on average?', '200', 'Rate times time.', ['1000 per s &times; 0.2 s.', 'Little law.', eq('200 connections')], check=200)
K.calc('h', 'A root has 3 children, each with 2 children. How many contexts stop when the root is cancelled, root included?', '10', 'Count the tree.', ['1 root.', '3 children.', '6 grandchildren.', eq('1 + 3 + 6 = 10')], check=10)

K.must('Making contexts', 'Background at the top, then WithCancel, WithTimeout, WithDeadline, WithCancelCause. defer cancel().')
K.must('Using them', 'ctx first parameter. select on ctx.Done(). Return ctx.Err(). Pass ctx to HTTP, SQL, gRPC calls.')
K.must('Errors', 'context.Canceled, context.DeadlineExceeded, context.Cause(ctx) for the reason.')
K.must('Tree', 'Cancel flows down only. Earliest deadline wins. r.Context() ends when the client goes.')
K.must('Values', 'Only request scoped data, unexported key types. Never store ctx in a struct or pass nil.')

T = K.topic(
    slug='go-context', topic='go-context', step=(2, 'Safe sharing and cancellation', 'go-c2', 'Locks, atomics, the race detector and context.', 'Advanced'),
    title='context: cancel, deadlines and values', short='context', badge='2.2', minutes=45,
    lead='Stop work nobody needs any more: create contexts with timeouts and cancel functions, watch ctx.Done, understand the context tree, and carry request values safely.',
    desc='Go context package, context.Background, WithCancel, WithTimeout, WithDeadline, WithCancelCause, context.Cause, WithValue, AfterFunc, ctx.Done, ctx.Err, Canceled, DeadlineExceeded, request context, cancellation propagation',
    summary='Context cancellation, deadlines, the context tree and request values.',
    keywords=['context', 'cancel', 'timeout', 'deadline', 'ctx.Done'],
    recap='<p>A context tells every part of a request when to stop. Pass it first, watch Done, and always call cancel.</p>',
    added='2026-12-03')
