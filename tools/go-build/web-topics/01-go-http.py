# Building real systems 1.1: HTTP servers. Checked against the net/http package docs (Handler, HandlerFunc,
# ResponseWriter, ListenAndServe, Server with ReadHeaderTimeout, ReadTimeout, WriteTimeout and IdleTimeout,
# Server.Shutdown, Client.Timeout), the Go 1.22 release notes and the blog post "Routing Enhancements for Go 1.22"
# (method patterns, wildcards {id} and {path...}, {$}, Request.PathValue, the most specific pattern wins, 405 with an
# Allow header, GET also matching HEAD), net/http/httptest, os/signal.NotifyContext and the Kubernetes default
# termination grace period of 30 seconds. Server runs are real runs with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-http')
K = Kit()

K.lesson('why', 'A web server in the standard library', f'''
<h3>An evening in the restaurant</h3>
<p>A guest sits down and says, &ldquo;The soup, please, without onions.&rdquo; The waiter writes it down and carries the slip into the kitchen. They do not give it to just anybody, but to the cook who does soups. The cook makes it, puts it on the counter, and the waiter brings it to the table. The guest has seen nothing of the kitchen, and the cook has not seen the guest.</p>
<p>A web server is this evening. The guest is the browser. The slip is the request. The waiter is the router. The cook is called a handler, and the plate is the response.</p>
<p>In many languages one has to fetch a framework for this, a finished kitchen with furniture. With Go the kitchen comes with it. The package <code>net/http</code> can take real load. Docker, Kubernetes and thousands of companies are using precisely this one.</p>
{gorun('hello', """
package main

import (
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
)

func hello(w http.ResponseWriter, r *http.Request) {
	name := r.URL.Query().Get("name")
	if name == "" {
		name = "Gopher"
	}
	w.Header().Set("Content-Type", "text/plain")
	fmt.Fprintf(w, "Hello, %s!", name)
}

func main() {
	srv := httptest.NewServer(http.HandlerFunc(hello))
	defer srv.Close()

	resp, err := http.Get(srv.URL + "/?name=Asha")
	if err != nil {
		fmt.Println(err)
		return
	}
	defer resp.Body.Close()
	body, _ := io.ReadAll(resp.Body)
	fmt.Println(resp.Status, resp.Header.Get("Content-Type"))
	fmt.Println(string(body))
}
""", {10: 'A handler function: write to w, read from r.',
      11: 'Read ?name= from the URL.',
      15: 'Headers must be set before the body is written.',
      16: 'Writing the body. Status 200 is sent automatically.',
      20: 'A real server on a free local port, ready for tests and demos.',
      23: 'A real HTTP request to it.',
      28: 'Always close the response body.'}, title='A real server and a real request')}
<h3>The two things that a cook gets</h3>
<p><code>func hello(w http.ResponseWriter, r *http.Request)</code>. The r is the slip. On it there is everything that the guest has said: the address, the header lines, the body. The w is the empty plate. What you put on it goes out.</p>
<p>The handler looks for a name on the slip, <code>?name=</code>. If there is none, it takes &ldquo;Gopher&rdquo;. Then it puts a label on the plate, &ldquo;this is plain text&rdquo;, and writes on it: Hello, Asha!</p>
<p>The w is a Writer. You know this from the chapter on files. This is why <code>Fprintf</code> fits, and why you could also let a file or a picture flow into it with <code>io.Copy</code>. The people who wrote Fprintf did not know anything about your web server.</p>
<h3>First the label, then the food</h3>
<p>There is an order that one has to keep to. First headers, then the status, then the content. As soon as the first byte of the content is on its way, the label can no longer be changed. If you do it nevertheless, then nothing happens, and in the log it says &ldquo;superfluous WriteHeader call&rdquo;. This line has kept many people busy for an afternoon.</p>
<p>If you say nothing about the status, then it is 200, &ldquo;all is well&rdquo;. In the output it says <code>200 OK text/plain</code>.</p>
<h3>One waiter per guest</h3>
<p>What the program does not show: each request runs in a goroutine of its own. If a thousand come at the same time, then there are a thousand cooks. You do not have to do anything for this. But you have to know it. If two handlers count in the same map, then you need a lock. This is the most frequent mistake in the first Go server that somebody writes. On your own computer there is only ever one guest. The race only comes when it is running in real life.</p>
{sh(['$ go run .                     # with http.ListenAndServe(":8080", mux) in main',
     '$ curl "localhost:8080/?name=Asha"',
     'Hello, Asha!'], 'Running it on your own computer')}
<h3>Following one request from the beginning</h3>
<p>Type <code>localhost:8080/?name=Asha</code> into the browser. It builds up a connection to your computer at door 8080. It sends a few lines of text: <code>GET /?name=Asha HTTP/1.1</code>, then which browser it is, which languages it understands, and then an empty line. That is the whole slip. You can look at it yourself with <code>curl -v</code>.</p>
<p>Go accepts the connection, starts a goroutine, reads the lines, and makes an <code>http.Request</code> out of them. It calls your function. You write into w. Go puts a first line in front of it, <code>HTTP/1.1 200 OK</code>, then the headers, an empty line, and what you have written. The browser reads the label, text/plain, and shows it.</p>
<p>There is no magic anywhere in between. It is text that goes back and forth. If at some point something strange happens, look at this text. Most puzzles dissolve when one sees what was really sent.</p>
''', kw=['net/http', 'Handler', 'HandlerFunc', 'ResponseWriter', 'Request', 'httptest'])

K.lesson('routing', 'Routing with ServeMux', f'''
<h3>The porter who knows every door</h3>
<p>In a large building somebody is sitting at the entrance. &ldquo;To the dentist, please.&rdquo; &ldquo;Second floor, on the left.&rdquo; &ldquo;I would like to deliver a parcel for the dentist.&rdquo; &ldquo;Then the back entrance, please.&rdquo; The same place, but something else is wanted, and so a different door.</p>
<p>A router looks at two things: where to, and what for. <code>GET /items</code> and <code>POST /items</code> have the same address. The one wants to look, the other wants to bring something.</p>
{viz('gomux')}
<h3>Watching the choice</h3>
<p>In the animation the request is <code>GET /items/42</code>. The router holds it against each pattern. <code>GET /items</code>: no, there is still something behind it. <code>GET /items/{{id}}</code>: yes, and id is 42. <code>POST /items</code>: no. <code>DELETE /items/{{id}}</code>: the address would fit, but nobody wants to delete here. In the end the most precise one wins.</p>
<p>Now choose PUT and <code>/items/7</code>. The address is known, but nobody has a door for PUT. The answer is 405, &ldquo;I know this place, but one cannot do this here&rdquo;. Then <code>/nothing</code>: 404, &ldquo;I do not know this place&rdquo;. These two numbers are often mixed up, and yet they tell whoever is looking for a mistake something completely different. With 404 look at the address, with 405 at the method.</p>
{gorun('mux', """
package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
)

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /items", func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprint(w, "all items")
	})
	mux.HandleFunc("GET /items/{id}", func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprint(w, "item ", r.PathValue("id"))
	})
	mux.HandleFunc("POST /items", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusCreated)
		fmt.Fprint(w, "created")
	})
	mux.HandleFunc("GET /files/{path...}", func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprint(w, "file ", r.PathValue("path"))
	})

	for _, req := range []string{"GET /items", "GET /items/42", "POST /items", "PUT /items/7", "GET /files/a/b.txt", "GET /nope"} {
		var method, path string
		fmt.Sscan(req, &method, &path)
		rec := httptest.NewRecorder()
		mux.ServeHTTP(rec, httptest.NewRequest(method, path, nil))
		fmt.Printf("%-18s -> %d %s\\n", req, rec.Code, strings.TrimSpace(rec.Body.String()))
	}
}
""", {11: 'NewServeMux is the router.',
      12: 'A method and a path in one pattern (Go 1.22).',
      15: '{id} is a wildcard for one path segment.',
      16: 'PathValue reads the wildcard.',
      19: 'Set a status code before writing the body.',
      22: '{path...} takes the rest of the path.',
      29: 'A recorder captures what the handler writes, with no network.'}, title='Go 1.22 patterns, tested with httptest')}
<h3>Curly brackets</h3>
<p><code>{{id}}</code> stands for precisely one piece between two slashes. With <code>r.PathValue("id")</code> one gets it out, and it is always a text. If you need a number, you have to convert it, and &ldquo;abc&rdquo; may come. Think of this. The address comes from outside.</p>
<p><code>{{path...}}</code> with three dots takes everything that still follows. In the output <code>file a/b.txt</code>, with the slash in it.</p>
<p>In the last line of the program there is something useful for you. No network is needed in order to try it out. <code>httptest.NewRecorder()</code> is a plate that writes down what is put on it. Six requests, six answers, in less than a thousandth of a second. This is how you test a server.</p>
<h3>If two fit</h3>
<p><code>/items/{{id}}</code> and <code>/items/new</code>. Both fit for <code>/items/new</code>. The more precise one wins, no matter in which order you have written them. If two are equally precise and it cannot be decided, then the program already stops when starting. This is annoying for one minute, and it saves you from searching for a week.</p>
<h3>Laying out the addresses</h3>
<p>It pays to write down the list of the doors before one builds the first of them. A shop: show all, show one, create one, change one, delete one. This makes five lines, and one sees at once whether something is missing or whether two mean the same thing.</p>
<p>Two small signs still. <code>/{{$}}</code> means precisely the home page and nothing below it. Without the dollar sign <code>/</code> would catch everything for which there is no other door, and instead of a 404 the visitor with a typing mistake would get the home page. And a pattern that ends in a slash, <code>/static/</code>, applies to everything below. This is what one wants for pictures and CSS.</p>
<p>If the list becomes long, with 60 lines, then divide it up. One function per area, <code>registerOrders(mux)</code>, <code>registerCustomers(mux)</code>. In main there are then five lines, and somebody who is new finds the right door in a minute.</p>
''', kw=['ServeMux', 'Go 1.22 routing', 'PathValue', 'wildcards', '405 Method Not Allowed', 'HandleFunc'])

K.lesson('middleware', 'Middleware: code around every request', f'''
<h3>The layers of a winter coat</h3>
<p>If you go outside in winter, you put on a shirt, then a pullover, then a coat. On coming home you take them off in reverse order. Nobody can take off the shirt first.</p>
<p>With a request there are things that always have to happen. Write down who came when. Check whether they are allowed in. Catch it if a cook burns their hand. If you wrote this into each of 80 handlers, then you would forget it in the eighty-first.</p>
<p>So one puts layers around it. Each is a function that gets a handler and gives back a handler. &ldquo;I will do something before, then I will call you, and then I will do something afterwards.&rdquo;</p>
{viz('gomiddle')}
<h3>In and out again</h3>
<p>In the animation there are three layers around the handler: Logger, Recover, Auth. The request goes in through all of them. The Logger notes the time. Recover puts up a net. Auth looks at the token, it is fine. Then the handler works. And then it goes back out in reverse order, and the Logger, which came first, is the last one to write how long it took.</p>
<p>Now take away the valid token. Auth says 401, and the handler learns nothing of it. The Logger does write its line nevertheless, since it is further out. This is a good thing. You want to know how often somebody is knocking without a key.</p>
<p>Then let the handler panic. Recover catches it, and a 500 goes out. The server is still alive.</p>
{gorun('onion', """
package main

import "fmt"

type Handler func(path string) string

func Logger(next Handler) Handler {
	return func(path string) string {
		fmt.Println("log: start", path)
		res := next(path)
		fmt.Println("log: done", res)
		return res
	}
}

func Auth(token string, next Handler) Handler {
	return func(path string) string {
		if token != "secret" {
			return "401 Unauthorized"
		}
		return next(path)
	}
}

func items(path string) string {
	return "200 OK items"
}

func main() {
	good := Logger(Auth("secret", items))
	bad := Logger(Auth("guess", items))
	fmt.Println(good("/items"))
	fmt.Println(bad("/items"))
}
""", {5: 'A tiny stand in for http.Handler.',
      7: 'Middleware takes a handler and returns a new one.',
      9: 'Work before the inner handler.',
      10: 'Call the next layer.',
      11: 'Work after it returns.',
      18: 'Auth can stop the request early.',
      30: 'Layers: Logger outside, Auth inside, items at the centre.'}, title='The middleware idea with plain functions')}
<h3>The idea with ten lines</h3>
<p>The first program does without the web altogether, so that one can see the idea. <code>Logger(Auth("secret", items))</code>. Items is in the middle, Auth around it, Logger around that. With the right token four lines appear, start, done, and the result. With the wrong one <code>items</code> never gets a turn.</p>
<p>Notice how a layer &ldquo;remembers&rdquo; the next one. <code>next</code> stands outside the inner function and is still there when it runs much later. This is the closure from the chapter on functions, and here it earns its living.</p>
{gorun('realmw', """
package main

import (
	"fmt"
	"log"
	"net/http"
	"net/http/httptest"
	"os"
)

func Recover(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer func() {
			if err := recover(); err != nil {
				log.Println("panic:", err)
				http.Error(w, "internal error", http.StatusInternalServerError)
			}
		}()
		next.ServeHTTP(w, r)
	})
}

func Auth(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "Bearer secret" {
			http.Error(w, "unauthorized", http.StatusUnauthorized)
			return
		}
		next.ServeHTTP(w, r)
	})
}

func main() {
	log.SetOutput(os.Stdout)
	log.SetFlags(0)
	mux := http.NewServeMux()
	mux.HandleFunc("GET /ok", func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, "fine") })
	mux.HandleFunc("GET /boom", func(w http.ResponseWriter, r *http.Request) { panic("nil map write") })
	h := Recover(Auth(mux))

	for _, c := range []struct{ path, auth string }{{"/ok", "Bearer secret"}, {"/ok", ""}, {"/boom", "Bearer secret"}} {
		req := httptest.NewRequest("GET", c.path, nil)
		req.Header.Set("Authorization", c.auth)
		rec := httptest.NewRecorder()
		h.ServeHTTP(rec, req)
		fmt.Println(c.path, rec.Code)
	}
}
""", {11: 'The standard middleware shape: func(http.Handler) http.Handler.',
      13: 'A deferred recover catches a panic in any inner handler.',
      16: 'http.Error writes a status and a message.',
      25: 'Check a header and stop with 401 if it is wrong.',
      39: 'Wrap the whole router.'}, title='Recover and Auth middleware with net/http')}
<h3>The same thing for real</h3>
<p><code>Recover</code> has a <code>defer</code> with a <code>recover()</code> in it. If something goes wrong anywhere inside, it lands here. <code>/boom</code> panics, &ldquo;nil map write&rdquo;, and the visitor gets a 500 with a friendly sentence. Without this net the connection would simply be cut. <code>/ok</code> with a token gives 200, without one 401.</p>
<p>The order is a decision. If Recover were inside Auth, then a panic in Auth would not be caught. The Logger at the outermost, so that it sees everything. Recover directly underneath. Then checking who it is. Then everything else.</p>
<h3>Which layer belongs where</h3>
<p>Suppose that you have six layers: an id for the request, a log, the net for panics, a limit for how often somebody may ask, the check of who it is, and a time limit. In which order?</p>
<p>The id first, so that all the others can write it down. Then the log, so that it also notes down what is turned away. Then the net. Then the limit, before the check, since checking a password is expensive on purpose, and somebody who tries out 10,000 passwords should be stopped before that. Then the check. Then the time limit for the actual work.</p>
<p>One can argue about details. But the question for each neighbouring pair is always the same: should A also see it if B turns somebody away? If yes, A belongs outside B. With this question you can put any six layers in order, even those you have never seen before.</p>
''', kw=['middleware', 'func(http.Handler) http.Handler', 'recover', 'logging', 'authentication'])

K.lesson('prod', 'Timeouts and graceful shutdown', f'''
<h3>Closing the shop properly</h3>
<p>At eight the shop closes. A good shop does not turn off the light at eight while people are still standing at the till. At eight the door is locked. Nobody new comes in. Whoever is inside is served to the end. Then the light goes off.</p>
<p>If you put up a new version, the old server has to stop. This often happens several times a day. If it simply falls over, then with each release a few dozen customers see a broken page. Always the same ones who were just paying.</p>
{gorun('shutdown', """
package main

import (
	"context"
	"errors"
	"fmt"
	"net"
	"net/http"
	"time"
)

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /slow", func(w http.ResponseWriter, r *http.Request) {
		time.Sleep(100 * time.Millisecond)
		fmt.Fprint(w, "finished")
	})
	srv := &http.Server{
		Handler:           mux,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      10 * time.Second,
		IdleTimeout:       60 * time.Second,
	}
	ln, _ := net.Listen("tcp", "127.0.0.1:0")
	go srv.Serve(ln)

	client := &http.Client{Timeout: 2 * time.Second}
	got := make(chan string)
	go func() {
		resp, err := client.Get("http://" + ln.Addr().String() + "/slow")
		if err != nil {
			got <- err.Error()
			return
		}
		defer resp.Body.Close()
		got <- resp.Status
	}()

	time.Sleep(20 * time.Millisecond)
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	err := srv.Shutdown(ctx)
	fmt.Println("shutdown error:", err)
	fmt.Println("in flight request:", <-got)

	_, err = client.Get("http://" + ln.Addr().String() + "/slow")
	fmt.Println("new request refused:", err != nil)
	fmt.Println(errors.Is(srv.ListenAndServe(), http.ErrServerClosed))
}
""", {18: 'A real Server value with timeouts, not bare ListenAndServe.',
      20: 'Protects against clients that send headers very slowly.',
      25: 'Port 0 asks the system for any free port.',
      28: 'Clients need a timeout too.',
      40: 'Pretend SIGTERM arrived while a request is running.',
      43: 'Shutdown waits for in flight requests, up to the context deadline.',
      45: 'The slow request still finishes with 200.',
      47: 'New connections are refused after shutdown.'}, title='Graceful shutdown: in flight work finishes (real run)')}
<h3>Following the shutdown</h3>
<p>A request comes that takes 100 milliseconds. After 20 the program says <code>Shutdown</code>. The door is locked. The request that is running is finished, <code>200 OK</code>. A new one is refused. And everything is orderly, <code>shutdown error: &lt;nil&gt;</code>.</p>
<p>The context with 5 seconds is the patience. If somebody is still standing at the till after that, then it is over nevertheless.</p>
<h3>Four clocks</h3>
<p>Look at the timeouts. <code>http.ListenAndServe(":8080", nil)</code>, as it stands in every example, has none at all. It waits for ever. Somebody can open a connection, send one letter per minute, and with a few thousand of these your server is full, without any effort. So always use a <code>http.Server</code> with times. For reading the header lines 5 seconds, for the whole reading 10, for writing 10, and for a connection on which nothing is happening 60.</p>
<p>If you are sending large files or a stream, then 10 seconds for writing are too little. Then set it differently for this one address. But set it.</p>
<p>The client needs a time as well, <code>http.Client{{Timeout: 2 * time.Second}}</code>. The ready made <code>http.Get</code> has none. If the other side hangs, then you hang with it.</p>
{gofile('main_signal.go', """
ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
defer stop()
go func() {
	if err := srv.ListenAndServe(); !errors.Is(err, http.ErrServerClosed) {
		log.Fatal(err)
	}
}()
<-ctx.Done()
shutdownCtx, cancel := context.WithTimeout(context.Background(), 25*time.Second)
defer cancel()
srv.Shutdown(shutdownCtx)
""", {1: 'ctx is cancelled when Ctrl+C or SIGTERM arrives.',
      8: 'Wait here until the signal.',
      9: '25 s fits inside the Kubernetes default of 30 s.'}, title='The usual main for a production server')}
<h3>What it looks like in main</h3>
<p>The signal to stop comes from outside. With Ctrl+C on your computer, with SIGTERM from Kubernetes. <code>signal.NotifyContext</code> turns it into a context, and <code>&lt;-ctx.Done()</code> waits for it. Then 25 seconds are given for finishing. Why 25? Because Kubernetes waits for 30 and then pulls the plug. One wants to be finished before that.</p>
<h3>Is anybody there</h3>
<p>Whoever looks after many copies of your server wants to know which of them are healthy. For this one builds two small doors. <code>/healthz</code> answers 200 as long as the program is alive at all. <code>/readyz</code> answers 200 only if it can really work, so if the database can be reached for example.</p>
<p>The difference matters when shutting down. If the signal to stop comes, let <code>/readyz</code> say &ldquo;no&rdquo; straight away, and then wait for a few seconds before you lock the door. In this time the distributor in front of it notices that nobody is to be sent here any more. If you lock immediately, there will still be a few people standing at the door who were sent there a second ago. These five seconds are the difference between &ldquo;nearly no errors&rdquo; and &ldquo;no errors&rdquo; with each release.</p>
''', kw=['http.Server', 'timeouts', 'graceful shutdown', 'SIGTERM', 'Shutdown', 'http.Client Timeout', 'signal.NotifyContext'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>A HandlerFunc and ListenAndServe, read query values, write text.</p>',
        '<p>ServeMux patterns with methods and {id}, status codes, httptest in tests.</p>',
        '<p>Middleware chains, http.Server timeouts, graceful shutdown, client timeouts.</p>',
        '<p>HTTP/2 and TLS, rate limiting, observability with OpenTelemetry, tuning Transport connection pools.</p>')}
{grow('Serve a page.', 'Route and test an API.', 'Run it safely in production.')}
<h3>How many can it serve</h3>
<p>A handler asks a database, and this takes 20 milliseconds. How many requests per second can the server manage? With one cook, 50. But there is one per guest. If 500 guests are there at the same time, then 500 times 50, so 25,000 per second, and the processor is hardly doing anything, because everybody is only waiting.</p>
<p>But will the database manage 500 at the same time? If it can only do 50, then 2,500 per second come out, and 450 goroutines are standing in a queue. You see that the web server is almost never the bottleneck. Whoever says, &ldquo;Go manages 100,000 requests per second&rdquo;, has measured a handler that says &ldquo;Hello&rdquo;. Yours does something. Look at what it is waiting for.</p>
<h3>A second example: the town hall of Szentendre</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the town hall of Szentendre, a small town on the Danube, Zsófia Bartha is sitting at the entrance. In the past people went through the corridors and knocked on each door. &ldquo;Is one registered here?&rdquo; &ldquo;No, here is the forestry.&rdquo; Now everybody goes to her first.</p>
<p>She has a sheet. Registering, room 4. Dogs, room 7. Registering dogs, also room 7. A woman says, &ldquo;Room 4, please.&rdquo; &ldquo;What for?&rdquo; &ldquo;To collect something.&rdquo; &ldquo;In room 4 one can only register,&rdquo; says Zsófia. &ldquo;Collecting is not possible there.&rdquo; A man asks for the harbour office. &ldquo;We do not have one,&rdquo; she says. &ldquo;You are on the wrong side of the river.&rdquo; Two answers, and each of them saves the person a different walk.</p>
<p>Before anybody goes in, the same thing always happens. She writes the time in a book. She looks whether they have an identity card with them. If not, they do not get past her. She writes this down as well, at the end of the month the mayor wants to know why people were sent away.</p>
<p>In room 7 it once happened that Mr Kerekes fainted. A woman with a dachshund had been standing in front of him. Nobody noticed for a while. Now there is a bell under each table, and Zsófia comes and says, &ldquo;I am sorry, something has gone wrong with us. Please come again tomorrow.&rdquo; The other rooms go on working. &ldquo;In the past we closed the whole building,&rdquo; she says.</p>
<p>Each visitor gets their own official, that is the pride of the town. On one Monday two were writing in the same register of graves at the same time. Since then there has been one pen on a chain.</p>
<p>There is a gentleman who comes each week, sits down, and begins to tell something. &ldquo;I would like...&rdquo; Then he looks out of the window. After five minutes Zsófia says kindly, &ldquo;Come back when you know.&rdquo; Before that he had occupied room 4 for entire mornings. He did not mean any harm. Later there was somebody who did mean it. He brought eleven friends along, and all of them looked out of the window.</p>
<p>At four she turns the key. Whoever is sitting inside is still seen to. At twenty past four she goes round, &ldquo;We are closing now,&rdquo; and at half past four the caretaker turns off the light, whether somebody is still there or not. &ldquo;He has done it once with me inside,&rdquo; says Zsófia.</p>
<h3>A wrong belief</h3>
<p>&ldquo;For a real server I need a framework.&rdquo; Before 2024 there was a good reason for it, since the router in the standard library could neither tell GET from POST nor pull out an id. Since Go 1.22 it can do both. A framework is still nice if you want a lot of ready made things, and there are chapters on Gin, chi and Echo in this course. But begin without one. Whoever has understood handler, router and middleware can read each of them in an afternoon, because all of them are made of the same three.</p>
{task('chain', 'm', 'Add a timing layer', '<p>Write a middleware <code>Tag</code> that adds <code>[tag]</code> before the inner result, and wrap <code>items</code> twice so the program prints <code>[A][B]items</code>.</p>', """
package main

import "fmt"

type Handler func() string

func items() string { return "items" }

func Tag(name string, next Handler) Handler {
	return next
}

func main() {
	h := Tag("A", Tag("B", items))
	fmt.Println(h())
}
""", """
package main

import "fmt"

type Handler func() string

func items() string { return "items" }

func Tag(name string, next Handler) Handler {
	return func() string {
		return "[" + name + "]" + next()
	}
}

func main() {
	h := Tag("A", Tag("B", items))
	fmt.Println(h())
}
""", '[A][B]items\n', 'Return a new func that adds the tag and calls next().')}
''', kw=['beginner', 'expert', 'middleware task'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through a visit to an office or a doctor and name the parts. Who is the router? What stands on the slip? Which layers do you go through before somebody deals with you, and in which order do you come out again? Who writes down that you were there?</p>
<p>And say the numbers: 200, 201, 401, 404, 405, 500. For each a sentence from everyday life. For 405 for example, &ldquo;You are at the right counter, but one cannot do this here.&rdquo;</p>
{recap([
    '<b>net/http</b> is a full web server. A handler has ServeHTTP(w, r).',
    '<b>ServeMux</b> (Go 1.22): "GET /items/{id}", r.PathValue, most specific wins, 405 and 404 for you.',
    '<b>Middleware</b>: func(http.Handler) http.Handler, stacked in layers. Recover, Auth, Logger.',
    '<b>Production</b>: http.Server timeouts, Shutdown on SIGTERM, http.Client with a Timeout.',
    '<b>httptest</b> tests handlers with NewRecorder or a real NewServer.'],
    'Building real systems 1.2: REST APIs with JSON.')}
''', kw=['summary'])

K.quiz('e', 'Which package gives Go its web server?', ['web', 'net/http', 'http/server', 'gin'], 1, 'Standard library.', 'No framework needed.')
K.quiz('e', 'A handler method is called?', ['Handle', 'ServeHTTP', 'Run', 'Serve'], 1, 'ServeHTTP(w, r).', 'HandlerFunc adapts a function.')
K.quiz('e', 'What reads {id} from "GET /items/{id}"?', ['r.Param("id")', 'r.PathValue("id")', 'r.URL.ID', 'mux.Var'], 1, 'Go 1.22.', 'PathValue.')
K.quiz('e', 'Why close resp.Body?', ['Style', 'To free the connection for reuse', 'It is required by the compiler', 'To read faster'], 1, 'Leaks.', 'defer resp.Body.Close().')
K.quiz('m', 'PUT /items/7 when only GET and DELETE /items/{id} exist?', ['404', '405 Method Not Allowed', '200', '500'], 1, 'Path matched.', 'The method did not.')
K.quiz('m', 'What shape does middleware have?', ['func(w, r)', 'func(http.Handler) http.Handler', 'func() error', 'interface{}'], 1, 'Wrapper.', 'Takes and returns a handler.')
K.quiz('m', 'Logger(Recover(Auth(h))). Which runs first on a request?', ['Auth', 'Logger', 'h', 'Recover'], 1, 'Outermost.', 'Out of it last on the way back.')
K.quiz('m', 'What does the default http.Client timeout do?', ['5 s', 'There is none, it can wait forever', '30 s', '60 s'], 1, 'Zero means none.', 'Always set Timeout.')
K.quiz('h', 'What does srv.Shutdown(ctx) do?', ['Kills all requests', 'Stops new connections and waits for active requests until ctx ends', 'Restarts', 'Nothing'], 1, 'Graceful.', 'ListenAndServe returns ErrServerClosed.')
K.quiz('h', 'Which timeout protects against very slow header senders?', ['IdleTimeout', 'ReadHeaderTimeout', 'Client.Timeout', 'WriteTimeout'], 1, 'Slowloris.', 'Set it on every server.')
K.quiz('x', 'Interview: how do you deploy a Go API on Kubernetes without dropping requests?', ['Kill -9', 'Handle SIGTERM with NotifyContext, call Shutdown within the 30 s grace period, and use readiness probes', 'Restart the cluster', 'Nothing needed'], 1, 'Graceful.', 'Shutdown plus probes.')

K.calc('e', 'The mux test sends 6 requests: 4 match, 1 gets 405, 1 gets 404. How many non 2xx replies?', '2', '405 and 404.', ['POST gives 201, still 2xx.', 'PUT gives 405.', 'GET /nope gives 404.', eq('2')], check=2)
K.calc('e', 'Three middleware layers wrap a handler. How many functions run on one request, handler included?', '4', 'Layers plus one.', ['Logger, Recover, Auth.', 'Plus the handler.', eq('4')], check=4)
K.calc('m', 'A server handles each request in 20 ms on one goroutine each. Requests in flight at 500 requests per second?', '10', 'Little law.', ['500 &times; 0.02 s.', 'L = rate &times; time.', eq('10 in flight')], check=10)
K.calc('m', 'Grace period 30 s, Shutdown timeout 25 s. Seconds left for cleanup after Shutdown gives up?', '5', 'Subtract.', ['30 &minus; 25.', 'Close DB pools, flush logs.', eq('5 s')], check=5)
K.calc('h', 'A slow request takes 100 ms, Shutdown starts at 20 ms. How long does Shutdown wait, in ms?', '80', 'The rest of the request.', ['100 &minus; 20.', 'It returns when the request ends.', eq('about 80 ms')], check=80)
K.calc('h', 'Without timeouts, an attacker opens 1,000 slow connections, each holding about 8 KB of buffers. KB used?', '8000', 'Count times size.', ['1,000 &times; 8 KB.', 'Plus 1,000 goroutines that never end.', eq('8,000 KB, about 8 MB')], check=8000)

K.must('Handlers', 'func(w http.ResponseWriter, r *http.Request). Set headers, then WriteHeader, then write the body.')
K.must('Routing', 'mux.HandleFunc("GET /items/{id}", h), r.PathValue("id"), {path...}, {$}. Most specific wins.')
K.must('Middleware', 'func(next http.Handler) http.Handler { return http.HandlerFunc(...) }. Recover, Auth, Logger.')
K.must('Production', 'http.Server{ReadHeaderTimeout, ReadTimeout, WriteTimeout, IdleTimeout}. signal.NotifyContext then srv.Shutdown(ctx).')
K.must('Clients and tests', 'http.Client{Timeout: ...}, defer resp.Body.Close(). httptest.NewRecorder, httptest.NewServer.')

T = K.topic(
    slug='go-http', topic='go-http', step=(1, 'Web services', 'go-w1', 'HTTP servers, REST APIs and databases.', 'Intermediate'),
    title='HTTP servers with net/http', short='HTTP servers', badge='1.1', minutes=50,
    lead='Build web servers with the standard library: handlers, Go 1.22 routing with methods and wildcards, middleware layers, timeouts, client settings and graceful shutdown for deployments.',
    desc='Go net/http server, Handler HandlerFunc ResponseWriter Request, ServeMux Go 1.22 patterns GET /items/{id} PathValue 405, middleware func(http.Handler) http.Handler, recover, auth, http.Server timeouts, graceful Shutdown SIGTERM, http.Client Timeout, httptest',
    summary='net/http handlers, routing, middleware, timeouts and graceful shutdown.',
    keywords=['net/http', 'ServeMux', 'middleware', 'Shutdown', 'PathValue'],
    recap='<p>Handlers answer requests, the mux routes them, middleware wraps them, and a Server with timeouts and Shutdown keeps production safe.</p>',
    added='2026-12-04')
