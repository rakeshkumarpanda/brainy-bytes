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
{talk('Think of a restaurant. A customer gives an order to the waiter, the waiter takes it to the right cook, and the cook sends back the dish. A web server works the same way. The browser sends a request, the router picks the right handler, and the handler writes a response. Many languages need a framework for this. Go has a production ready web server in its standard library, the net slash http package, the same one used inside tools like Docker, Kubernetes and Caddy. A handler is anything with one method, ServeHTTP, which gets a ResponseWriter to write to and a Request to read.')}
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
{sh(['$ go run .                     # with http.ListenAndServe(":8080", mux) in main',
     '$ curl "localhost:8080/?name=Asha"',
     'Hello, Asha!'], 'Running it on your own computer')}
''', kw=['net/http', 'Handler', 'HandlerFunc', 'ResponseWriter', 'Request', 'httptest'])

K.lesson('routing', 'Routing with ServeMux', f'''
{talk('A router is the waiter who knows which cook handles which dish. Since Go 1.22, the standard ServeMux understands methods and wildcards, so most apps no longer need a third party router. GET slash items slash curly id matches slash items slash 42 and r dot PathValue of id gives 42. When two patterns match, the most specific one wins. If the path matches but the method does not, Go answers 405 Method Not Allowed. Try different requests below.')}
{viz('gomux')}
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
''', kw=['ServeMux', 'Go 1.22 routing', 'PathValue', 'wildcards', '405 Method Not Allowed', 'HandleFunc'])

K.lesson('middleware', 'Middleware: code around every request', f'''
{talk('Some jobs must happen for every request: logging, checking the login, catching crashes, adding security headers. Writing them in every handler would be messy. Middleware is a function that takes a handler and returns a new handler that does something before and after calling the original one. You stack them like layers of an onion. The first program shows the idea with plain functions, so you can step through it line by line. The second is the real thing with net slash http.')}
{viz('gomiddle')}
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
''', kw=['middleware', 'func(http.Handler) http.Handler', 'recover', 'logging', 'authentication'])

K.lesson('prod', 'Timeouts and graceful shutdown', f'''
{talk('The quick server from ListenAndServe has no timeouts, so a slow or bad client can hold a connection forever. In production, build an http dot Server with timeouts. And when you deploy a new version, the platform sends the process a SIGTERM signal. Kubernetes then waits 30 seconds by default before killing it. A graceful server stops taking new requests, lets the ones in flight finish, and then exits, so no customer sees an error during a deploy. Clients need timeouts too: the default http dot Client waits forever.')}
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
''', kw=['http.Server', 'timeouts', 'graceful shutdown', 'SIGTERM', 'Shutdown', 'http.Client Timeout', 'signal.NotifyContext'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>A HandlerFunc and ListenAndServe, read query values, write text.</p>',
        '<p>ServeMux patterns with methods and {id}, status codes, httptest in tests.</p>',
        '<p>Middleware chains, http.Server timeouts, graceful shutdown, client timeouts.</p>',
        '<p>HTTP/2 and TLS, rate limiting, observability with OpenTelemetry, tuning Transport connection pools.</p>')}
{grow('Serve a page.', 'Route and test an API.', 'Run it safely in production.')}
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
