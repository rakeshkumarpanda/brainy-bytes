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
<h3>The cancelled order</h3>
<p>You order a pizza on your telephone, and after two minutes your sister comes home and has brought food. You press &ldquo;Cancel&rdquo;. What should happen? The kitchen does not put the pizza in the oven. The driver does not start the scooter. The money is not taken. All three have to hear about it, although you have spoken to none of them.</p>
<p>If nobody passes it on, the pizza is baked, carried across the town, and thrown away. Nobody was wicked. The message had simply stopped at the counter.</p>
<p>In a server this happens a thousand times a day. Somebody opens a page, it takes too long for them, and they close it. The database goes on working on a query whose answer nobody will read. Because it is busy, the next page takes longer as well, so more people close theirs. This is how servers go down on days on which not much is going on.</p>
<p>A context is the piece of paper that travels along with the order. On it there is written, &ldquo;By when does this have to be finished, and is it still wanted at all?&rdquo; Everybody who does something for this order carries it with them and can look at it.</p>
{viz('goctx')}
<h3>Following a deadline</h3>
<p>In the animation a request may take 500 milliseconds. Two pieces of work begin, a look into the cache and a query to the database. Both get the same paper.</p>
<p>After 100 the cache is finished. After 500 the time is up. The query, which would have needed 800, sees this and gives up. The connection to the database is free again, for somebody else. The answer to the user is &ldquo;Sorry, it took too long&rdquo;. This is not nice, but it is an answer, and it came after half a second.</p>
<p>Now set the user to 200, so they close the page after 200 milliseconds. Everything that is still running stops at this moment. The cache had been finished for a while. The reason is now a different one: not the time, but Canceled.</p>
<p>Then turn the timeout up to 1,000. Now everything is finished in time, and nobody notices that there was a paper at all. This is the normal case.</p>
{table(['Function', 'Gives you'], [
    ['<code>context.Background()</code>', 'The empty root context, in main and tests'],
    ['<code>context.TODO()</code>', 'A placeholder while you are not sure which context to use'],
    ['<code>context.WithCancel(parent)</code>', 'A child plus a cancel function'],
    ['<code>context.WithTimeout(parent, d)</code>', 'A child that cancels itself after d'],
    ['<code>context.WithDeadline(parent, t)</code>', 'A child that cancels itself at time t'],
    ['<code>context.WithCancelCause(parent)</code> (Go 1.20)', 'Cancel with a reason, read with context.Cause'],
    ['<code>context.WithValue(parent, key, v)</code>', 'Attach request scoped data, such as a request ID'],
    ['<code>context.AfterFunc(ctx, f)</code> (Go 1.21)', 'Run f when ctx is done']])}
<h3>Which ones you really need</h3>
<p>From the table you need three on nearly every day. <code>Background()</code> at the very beginning, in main. <code>WithTimeout</code> if something may only take a certain time. <code>WithCancel</code> if you want to stop it yourself. In a web server you get one as a gift with each request, <code>r.Context()</code>, and this one is stopped by itself when the user goes away.</p>
<h3>Without a context, step by step</h3>
<p>It is worth going through the bad case once with numbers. A database allows 20 queries at the same time. One query normally takes 50 milliseconds, so it manages 400 per second. Now something is wrong with one table, and a query takes 5 seconds. The database now manages 4 per second. 200 requests are coming in per second. After one second 196 are waiting, after ten seconds nearly 2,000. The users have long since pressed &ldquo;reload&rdquo;, so for each of them there are now two queries.</p>
<p>With a limit of 500 milliseconds the picture changes. Each query is given up after half a second, so 40 places per second become free. The page with the broken table still does not work. But all the other pages, which only need 50 milliseconds, get through again. The fault stays where it is and does not spread over the whole house. This is the real reason for time limits in a server. They are not there for the slow request. They are there for all the others.</p>
''', kw=['context', 'cancellation', 'deadline', 'request scoped', 'context.Background'])

K.lesson('cancel', 'Cancel and deadlines in code', f'''
<h3>The diver&rsquo;s line</h3>
<p>A diver goes down with a line. The person on the boat gives two tugs, &ldquo;come up&rdquo;. The diver does not fall upwards. They feel it, finish what they are doing with their hands, and come up. If they do not pay attention to the line, one can tug as much as one likes.</p>
<p>This is the most important thing about contexts. <code>cancel()</code> stops nothing. It gives a sign. The goroutine has to look at it. In Go nobody can be killed from outside, and that is good, because otherwise somebody might be holding a lock at that moment, and it would be locked for ever.</p>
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
<h3>A download with a limit</h3>
<p><code>download</code> fetches ten parts, each takes 10 milliseconds. In each round <code>select</code> waits for two things, for the part and for <code>ctx.Done()</code>. This is the line. It is a channel that is closed when it is over.</p>
<p>The limit is 35 milliseconds. After 10, 20 and 30 there is one part each. In the middle of the fourth the time is up. The function returns, reports 3 parts and says why: <code>context deadline exceeded</code>. The program only checks whether it was between 2 and 4, since the clock in a computer is not exact to the millisecond.</p>
<p>In the second half somebody cancels before it has even begun. <code>context canceled</code>. Two different reasons, and the caller can tell them apart with <code>errors.Is</code>. With &ldquo;exceeded&rdquo; one may try again. With &ldquo;canceled&rdquo; nobody is interested any longer, and trying again would be nonsense.</p>
<h3>Always hang the line back</h3>
<p><code>defer cancel()</code> stands directly under <code>WithTimeout</code>. Even if the work was finished long before the time was up. Otherwise the clock goes on running in the background, together with everything that is attached to it. The tool <code>go vet</code> complains if you forget it. Calling it twice does no harm.</p>
{note('Never store a context inside a struct and never pass nil. Pass ctx as the first argument through every call that does I/O or might take a while.', 'warn')}
<h3>How to build it into your own loop</h3>
<p>If your function calls something that takes a context itself, a query, an HTTP request, then just pass it on. They look at it for you. If it calculates for a long time without waiting for anything, then look yourself from time to time, <code>if ctx.Err() != nil</code>. Not at every step. Every thousandth is enough. A person who has to come up does not need to feel for the line at every stroke.</p>
<h3>Trying again, within the same time</h3>
<p>One often wants to try something a second time when it has failed. With a context this can be done properly. The whole thing gets 1 second. In a loop there is one attempt with a short limit of 200 milliseconds of its own. If it fails, one waits a little, 50 milliseconds, then 100, then 200, and in the meantime also listens to <code>ctx.Done()</code>.</p>
<p>Attempt, 200, wait 50, that makes 250. Attempt, 200, wait 100, that makes 550. Attempt, 200, wait 200, that makes 950. For a fourth attempt there are only 50 left, so it is cut off, and the caller gets &ldquo;deadline exceeded&rdquo; after precisely one second. They were promised one second, and it became one second. Without the outer context, attempts and pauses add up, and nobody can say any longer how long it may take at worst.</p>
''', kw=['ctx.Done', 'ctx.Err', 'context.Canceled', 'DeadlineExceeded', 'WithTimeout', 'defer cancel'])

K.lesson('tree', 'The context tree', f'''
<h3>The closed road</h3>
<p>A city closes the main road. The three side streets that branch off from it can then not be reached either. But if one side street is dug up, the main road stays open, and so do the other two.</p>
<p>Contexts are attached to each other like this. Each With function makes a new one from an old one. Whoever cancels at the top closes everything below. Whoever cancels below closes only their own branch.</p>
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
<h3>Going through the small tree</h3>
<p>At the root there are two branches, one for the database and one for the cache. The cache is cancelled, with a reason: &ldquo;cache server is down&rdquo;. The output says <code>context canceled</code>, and next to it the reason. The database: still fine. The root: still fine.</p>
<p>Then the root is cancelled. Now the database is finished as well, although nobody has said anything to it directly.</p>
<h3>Why a reason is worth something</h3>
<p>&ldquo;canceled&rdquo; only says that somebody has stopped it. In a log at night this is little. Was it the user, the shutdown, or an error in another part? With <code>WithCancelCause</code> one writes it down, and with <code>context.Cause(ctx)</code> one reads it again. It costs one argument.</p>
<h3>The earlier appointment wins</h3>
<p>A child may have a shorter time than its parent, never a longer one. If the whole request may take 500 milliseconds and you give 2 seconds to the query, then it still stops after 500. This is as with a shop that closes at six. You may tell your assistant to work until eight, but the lights go out at six.</p>
<p>It is worth planning this. 500 altogether, of these 300 for the database, so 200 are left, to say something sensible if the database does not answer. If both have 500, then the time for the apology is missing too.</p>
<h3>What must not be cancelled along with it</h3>
<p>Sometimes something has to go on although the request is over. The order has been saved, and now a confirmation is to be sent by email. If you take the context of the request for this, then the email is cut off as soon as the answer has gone out to the browser, since then the request is finished and its context is closed. This is a frequent and puzzling mistake. &ldquo;Sometimes the emails do not arrive.&rdquo;</p>
<p>For this there is <code>context.WithoutCancel(ctx)</code> since Go 1.21. It keeps what is attached, so the number for the log, but cuts through the line. And then give it a limit of its own, half a minute for instance. It should be free from the request. It should not be free from any limit at all.</p>
''', kw=['context tree', 'parent context', 'child context', 'WithCancelCause', 'context.Cause', 'propagation'])

K.lesson('values', 'Values and the rules of context', f'''
<h3>The number on the wrist</h3>
<p>In hospital each patient gets a band on their wrist with a number. When blood is taken, this number is written on the tube. The laboratory writes it on the result. If somebody has a question later, they look for this number and find everything, no matter through how many hands it went.</p>
<p>A context can carry such a thing along. A number for the request, so that in the log one can find all the lines that belong together.</p>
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
<h3>Reading the program</h3>
<p>At the beginning &ldquo;req-42&rdquo; is attached. After this two messages are written, and each one takes the number from the context by itself. <code>[req-42] order received</code>, <code>[req-42] payment ok</code>. If 300 orders are running through each other, you look for req-42 and see only this one.</p>
<p>The key is a type of its own, <code>ctxKey</code>. If one simply took the text &ldquo;requestID&rdquo;, then another package might take the same text for something else, and one would overwrite the other without anybody noticing. With a type that is not visible outside this cannot happen.</p>
<p><code>Value</code> gives back <code>any</code>, so one unpacks it with the second value. If nothing is attached, the number is empty, and nothing breaks.</p>
<h3>What does not belong on the band</h3>
<p>On a wrist band there is no list of medication, and certainly not the keys to the pharmacy. It would be practical, everybody would always have everything with them. But nobody could see from the outside any longer what a function needs.</p>
<p>If a function needs a database, then this should stand in its brackets. If it stands there, one sees it, and the compiler checks it. If it is hidden in the context, one only learns it when it goes wrong. So the test is this: would the function do the same without this value, only with worse log lines? Then it may go on the band. Otherwise it is a parameter.</p>
{steps('The rules of context', ['Pass ctx as the first parameter, named ctx.', 'Never pass a nil context. Use context.TODO if unsure.', 'Always call the cancel function, usually with defer.', 'Use values only for request scoped data, with an unexported key type.', 'Do not store contexts in structs.', 'Check ctx.Done or pass ctx on to every slow call (HTTP, SQL, gRPC).'])}
<h3>How it gets into every request</h3>
<p>In a web server one does not write this by hand in every function. At the entrance there is a small layer through which each request goes, called middleware. It makes a number, attaches it, and passes the request on. From there on everybody who has the context has the number as well. The log functions take it out by themselves.</p>
<p>If your program calls another one, then send the number along in a header line. The other one attaches it again on its side. So somebody who is looking for a fault at night can follow a single order through seven programs, with one search. This is worth more than any amount of beautiful log lines without a number.</p>
''', kw=['context.WithValue', 'request ID', 'context key type', 'context rules', 'context.TODO'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Make a context with a timeout and pass it to a function.</p>',
        '<p>Watch ctx.Done in select, check ctx.Err, defer cancel, use r.Context() in handlers.</p>',
        '<p>Context trees, WithCancelCause, AfterFunc, WithoutCancel for work that must outlive a request.</p>',
        '<p>Designing libraries that respect cancellation everywhere, and propagating deadlines across services with gRPC and HTTP headers.</p>')}
{grow('Add timeouts.', 'Cancel trees of work.', 'Design cancellable APIs.')}
<h3>Planning a time budget</h3>
<p>A page has to be there after 800 milliseconds. It calls three services one after the other. The first normally needs 60, the second 150, the third 90. Together 300. This looks relaxed. But on a bad day the second needs two seconds.</p>
<p>If you give each of them the whole context, then the second one eats up everything, the third gets nothing, and the page fails completely. If you give the second one 400 of its own, then it is cut off on the bad day after 60 + 400 = 460. There are still 340 left for the third, which needs 90. The page appears after 550 milliseconds, only without the recommendations, for example. The users hardly notice.</p>
<p>This is worth more than any optimisation. Decide for each call how much it is worth to you, and what you do if it does not come.</p>
<h3>A second example: the search at Lake Titicaca</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a village at Lake Titicaca an old man, Don Eusebio, is missing. He went out in the afternoon in his reed boat and has not come back. Paulina Mamani, who runs the harbour, sends out people. Three boats on the water, two groups along the shore. One group on the shore divides up again, two look in the huts.</p>
<p>&ldquo;Until when?&rdquo; asks somebody. &ldquo;Until six,&rdquo; says Paulina. &ldquo;After that it is dark and I have to look for you as well.&rdquo; One of the groups wants to go on until eight. She shakes her head. They can decide for themselves to turn back earlier. Later is not possible.</p>
<p>At half past four the nephew rings from La Paz. Don Eusebio is sitting in his kitchen. He took the bus. Paulina rings the bell in the harbour. It means &ldquo;stop, come back&rdquo;. The bell pulls nobody out of the water. The boats have to hear it. Two hear it at once. The third has its motor running and hears nothing. They search until it is dark. Since then there has been a rule that every quarter of an hour one switches off the motor and listens for a minute.</p>
<p>The groups on the shore have passed it on, the leader to the two at the huts. &ldquo;Nobody told us anything,&rdquo; said somebody the previous year. &ldquo;I knew that it was over, but I did not know that you did not know.&rdquo;</p>
<p>One boat had come back at four because the motor was spluttering. For the others this meant nothing, they went on searching. &ldquo;Engine damage&rdquo;, Paulina wrote behind its number and not only &ldquo;back&rdquo;. When the insurance asked in October, she was glad about these two words.</p>
<p>Each group had a slip in their pocket with the name of the search, &ldquo;Eusebio, 14 March&rdquo;. When something was found, a hat, a paddle, one wrote this on it. In the same week a dog and two sheep were missing. Without the slips there would have been an old man with a dog lead. One young man had also written down on the slip which motor oil the boat needs. &ldquo;That is written in the boat,&rdquo; said Paulina. &ldquo;On the slip there is only what one needs to know in order to know where something belongs.&rdquo;</p>
<p>At six she takes down the lamp at the harbour. She does this every time, whether they have found somebody or not. A lamp that goes on burning means that somebody is still out there.</p>
<h3>A wrong belief</h3>
<p>&ldquo;When I call cancel, the goroutine is stopped.&rdquo; It gets a sign. If in its loop there is no select, no ctx.Err() and no call that takes the context, then it goes on until it is finished, or for ever. If you have built in a timeout and it does not work, then look along the path where the paper was put down. Mostly somebody wrote <code>context.Background()</code> in the middle, because the function had no parameter for it. From there on everything below is cut off.</p>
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
<p>Take a job from your everyday life that goes through several hands. A repair in the flat for instance: you, the caretaker, the firm, the plumber. What happens if you cancel? Who would have to learn of it, and who would pass it on? Where does the message normally get stuck?</p>
<p>And answer: a parent has 500 milliseconds, the child asks for 800. When is it over? After 500. The child has 200. When is it over? After 200, and the parent goes on.</p>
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
