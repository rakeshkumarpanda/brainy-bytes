//@note A web server in Go has two ways to end. Close breaks every connection, and Shutdown waits for the open requests by itself. The program uses Close and does the waiting in the balancer, so that every step can be seen.
// A release: server B is replaced while eight users keep sending requests that take 50 ms each.
// First B is simply switched off. Then it is drained: no new requests, finish the old ones, stop.
package main

import (
	"cmp"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strconv"
	"sync"
	"time"
)

func start(address string) *http.Server {
	listener, err := net.Listen("tcp", address)
	if err != nil {
		log.Fatal(err)
	}
	server := &http.Server{Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		time.Sleep(50 * time.Millisecond)
		fmt.Fprint(w, "ok")
	})}
	go server.Serve(listener)
	return server
}

func request(address string) bool {
	answer, err := http.Get("http://" + address + "/")
	if err != nil {
		//@ A refused or broken connection is a failed request for the user.
		return false
	}
	defer answer.Body.Close()
	_, err = io.Copy(io.Discard, answer.Body)
	return err == nil && answer.StatusCode == http.StatusOK
}

func release(polite bool, a, b string) (ok, failed int) {
	serverA, serverB := start(a), start(b)
	pool := []string{a, b} // where the balancer sends new requests
	openOn := map[string]int{}
	var mu sync.Mutex // guards pool, openOn and the results
	stop := time.Now().Add(1500 * time.Millisecond)

	user := func(n int) {
		for i := n; time.Now().Before(stop); i++ {
			mu.Lock()
			//@ The balancer picks a server from the pool, in turn.
			address := pool[i%len(pool)]
			openOn[address]++
			mu.Unlock()
			good := request(address)
			if !good {
				time.Sleep(50 * time.Millisecond)
			}
			mu.Lock()
			openOn[address]--
			if good {
				ok++
			} else {
				failed++
			}
			mu.Unlock()
		}
	}
	onlyA := func() {
		mu.Lock()
		defer mu.Unlock()
		pool = []string{a}
	}
	openOnB := func() int {
		mu.Lock()
		defer mu.Unlock()
		return openOn[b]
	}

	var users sync.WaitGroup
	for n := range 8 {
		users.Go(func() { user(n) })
	}
	time.Sleep(400 * time.Millisecond)
	if polite {
		//@ Step 1 of the polite way: leave the pool, so no new request comes.
		onlyA()
		//@ Step 2: wait until nothing is open on B.
		for openOnB() > 0 {
			time.Sleep(5 * time.Millisecond)
		}
	}
	//@ Step 3: now it can stop.
	serverB.Close()
	if !polite {
		//@ The rude way: the pool is corrected only after the checks have noticed.
		time.Sleep(300 * time.Millisecond) // the health check needs a moment to notice
		onlyA()
	}
	users.Wait()
	serverA.Close()
	return ok, failed
}

func main() {
	base, err := strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	if err != nil {
		log.Fatal(err)
	}
	a, b := fmt.Sprintf("127.0.0.1:%d", base+100), fmt.Sprintf("127.0.0.1:%d", base+200)
	for _, polite := range []bool{false, true} {
		ok, failed := release(polite, a, b)
		title, bad := "switched off ", strconv.Itoa(failed)
		if polite {
			title = "drained first"
		}
		if failed == 0 {
			bad = "none"
		}
		fmt.Println(title, "-> failed requests:", bad, "of about", (ok+failed+5)/10*10)
	}
}
