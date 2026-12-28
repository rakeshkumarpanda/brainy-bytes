//@note A Go web server always starts a goroutine, a very light thread, for every connection. To show a server that handles one request at a time, the first run puts a lock around the handler.
//@varies The second line speaks of a goroutine per request in place of a thread. The times are the same.
// Five requests at once against a server that handles one at a time, then against one that
// starts a goroutine per request. Each request waits 0.2 s, as if it were waiting for a database.
package main

import (
	"cmp"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"sync"
	"time"
)

var address = "127.0.0.1:" + cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")

func slow(w http.ResponseWriter, r *http.Request) {
	//@ Every request sleeps 0.2 s, like a wait for the database. The processor is idle during the sleep.
	time.Sleep(200 * time.Millisecond)
	fmt.Fprint(w, "ok")
}

// oneAtATime lets a request in only when the one before it is done.
func oneAtATime(next http.HandlerFunc) http.HandlerFunc {
	var door sync.Mutex
	return func(w http.ResponseWriter, r *http.Request) {
		door.Lock()
		defer door.Unlock()
		next(w, r)
	}
}

func oneRequest() {
	resp, err := http.Get("http://" + address)
	if err != nil {
		log.Fatal(err)
	}
	defer resp.Body.Close()
	if _, err := io.ReadAll(resp.Body); err != nil {
		log.Fatal(err)
	}
}

func fiveAtOnce() time.Duration {
	start := time.Now()
	var clients sync.WaitGroup
	for range 5 {
		//@ Five clients at the same moment, each in its own goroutine.
		clients.Go(oneRequest)
	}
	clients.Wait()
	return time.Since(start)
}

func test(name string, handler http.HandlerFunc) {
	listener, err := net.Listen("tcp", address)
	if err != nil {
		log.Fatal(err)
	}
	server := &http.Server{Handler: handler}
	go server.Serve(listener)
	took := fiveAtOnce()
	server.Close()
	fmt.Printf("%-24s 5 requests took %.1f s\n", name, took.Seconds())
}

func main() {
	//@ The same handler and the same port, only the lock is gone in the second line.
	test("one request at a time", oneAtATime(slow))
	test("a goroutine per request", slow)
}
