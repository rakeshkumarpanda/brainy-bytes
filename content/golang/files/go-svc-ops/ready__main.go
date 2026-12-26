package main

import (
	"context"
	"fmt"
	"net"
	"net/http"
	"sync"
	"sync/atomic"
	"time"
)

// server is one copy of a service. Its readiness can be switched off.
type server struct {
	http  *http.Server
	url   string
	ready atomic.Bool
}

func start() *server {
	s := &server{}
	s.ready.Store(true)
	mux := http.NewServeMux()
	mux.HandleFunc("GET /readyz", func(w http.ResponseWriter, r *http.Request) {
		if !s.ready.Load() {
			http.Error(w, "closing", http.StatusServiceUnavailable)
		}
	})
	mux.HandleFunc("GET /work", func(w http.ResponseWriter, r *http.Request) { time.Sleep(20 * time.Millisecond) })
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		panic(err)
	}
	s.http = &http.Server{Handler: mux}
	s.url = "http://" + ln.Addr().String()
	go s.http.Serve(ln)
	return s
}

// stop closes the server. With a delay it first says that it is not ready and goes on working.
func (s *server) stop(delay time.Duration) {
	s.ready.Store(false)
	time.Sleep(delay)
	s.http.Shutdown(context.Background())
}

func run(name string, delay time.Duration) {
	servers := []*server{start(), start()}
	client := &http.Client{Transport: &http.Transport{DisableKeepAlives: true}, Timeout: time.Second}
	ok := func(url string) bool {
		res, err := client.Get(url)
		if err != nil {
			return false
		}
		res.Body.Close()
		return res.StatusCode == http.StatusOK
	}

	// the load balancer asks each server for its readiness every 200 ms and remembers the answer
	var up [2]atomic.Bool
	for i := range servers {
		up[i].Store(true)
		go func() {
			for range time.Tick(200 * time.Millisecond) {
				up[i].Store(ok(servers[i].url + "/readyz"))
			}
		}()
	}

	var good, failed atomic.Int64
	var wg sync.WaitGroup
	begin, next := time.Now(), 0
	var once sync.Once
	for time.Since(begin) < 1500*time.Millisecond {
		if time.Since(begin) > 450*time.Millisecond {
			once.Do(func() { go servers[0].stop(delay) }) // the deploy takes server 0 away
		}
		for next++; !up[next%2].Load(); next++ {
		}
		s := servers[next%2]
		wg.Go(func() {
			if ok(s.url + "/work") {
				good.Add(1)
			} else {
				failed.Add(1)
			}
		})
		time.Sleep(5 * time.Millisecond)
	}
	wg.Wait()
	fmt.Printf("%-28s requests failed: %t\n", name, failed.Load() > 0)
	if failed.Load() > 0 {
		fmt.Printf("  %d of %d in this run\n", failed.Load(), failed.Load()+good.Load())
	}
	servers[1].stop(0)
}

func main() {
	run("Shutdown at once", 0)
	run("not ready, wait, Shutdown", 500*time.Millisecond)
}
