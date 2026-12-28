//@note A pool is a channel of jobs and a fixed number of goroutines that take from it. In a real project the package golang.org/x/sync/semaphore is often enough, because goroutines are cheap and only their number at one neighbour must be limited.
// One service, two neighbours on a real server. The reviews hang, the stock is healthy.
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
	"sync/atomic"
	"time"
)

var address = "127.0.0.1:" + cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")

func neighbours(w http.ResponseWriter, r *http.Request) {
	//@ The reviews hang. The stock is as quick as ever.
	if r.URL.Path == "/reviews" {
		time.Sleep(2 * time.Second)
	} else {
		time.Sleep(20 * time.Millisecond)
	}
	fmt.Fprint(w, "ok")
}

func fetch(path string) {
	response, err := http.Get("http://" + address + path)
	if err != nil {
		log.Fatal(err)
	}
	defer response.Body.Close()
	io.Copy(io.Discard, response.Body)
}

type Pool chan func()

func newPool(workers int) Pool {
	pool := make(Pool, 100)
	for range workers {
		go func() {
			for job := range pool {
				job()
			}
		}()
	}
	return pool
}

// 20 customers want reviews and 20 want to buy. Who has waited less than half a second?
func minute(poolFor func(path string) Pool) int64 {
	var quick atomic.Int64
	var jobs sync.WaitGroup
	for range 20 {
		for _, path := range []string{"/reviews", "/stock"} {
			//@ The clock starts when the customer comes and not when a worker has time for him.
			came := time.Now()
			jobs.Add(1)
			poolFor(path) <- func() {
				defer jobs.Done()
				fetch(path)
				if path == "/stock" && time.Since(came) < 500*time.Millisecond {
					quick.Add(1)
				}
			}
		}
	}
	jobs.Wait()
	return quick.Load()
}

func main() {
	listener, err := net.Listen("tcp", address)
	if err != nil {
		log.Fatal(err)
	}
	server := &http.Server{Handler: http.HandlerFunc(neighbours)}
	defer server.Close()
	go server.Serve(listener)

	//@ Everybody shares the same ten workers.
	one := newPool(10)
	fmt.Println("one pool of 10 workers:     buyers served quickly:", minute(func(string) Pool { return one }), "of 20")
	//@ The same ten workers, divided.
	shares := map[string]Pool{"/reviews": newPool(4), "/stock": newPool(6)}
	fmt.Println("4 for reviews, 6 for stock: buyers served quickly:", minute(func(path string) Pool { return shares[path] }), "of 20")
}
