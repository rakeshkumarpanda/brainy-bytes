// 1.1 What happens when you open a link
// Program "workers" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run workers.go.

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
	test("one request at a time", oneAtATime(slow))
	test("a goroutine per request", slow)
}
