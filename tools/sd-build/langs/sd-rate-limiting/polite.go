//@note The server of net/http runs every request in its own goroutine, so a mutex protects the map with the buckets. The client gives a refusal back as a normal answer and not as an error.
// A server with a limit and two clients that each need 10 answers. One reads the waiting time, one does not.
package main

import (
	"fmt"
	"log"
	"math"
	"net"
	"net/http"
	"os"
	"strconv"
	"sync"
	"time"
)

//@ Four at once, then two per second for each key.
const size, rate = 4, 2

type bucket struct {
	tokens float64
	last   time.Time
}

type shop struct {
	mu      sync.Mutex
	buckets map[string]bucket
}

// take says whether the request may pass, and how many tokens were there.
func (s *shop) take(who string) (bool, float64) {
	//@ One process, so a lock around the decision is enough here.
	s.mu.Lock()
	defer s.mu.Unlock()
	now := time.Now()
	b, known := s.buckets[who]
	if !known {
		b = bucket{tokens: size, last: now}
	}
	tokens := min(size, b.tokens+now.Sub(b.last).Seconds()*rate)
	if tokens < 1 {
		s.buckets[who] = bucket{tokens, now}
		return false, tokens
	}
	s.buckets[who] = bucket{tokens - 1, now}
	return true, tokens
}

func (s *shop) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	ok, tokens := s.take(r.Header.Get("X-Api-Key"))
	if ok {
		fmt.Fprint(w, "here you are")
		return
	}
	seconds := (1 - tokens) / rate
	//@ Retry-After has whole seconds, so round up, or the client is early.
	w.Header().Set("Retry-After", strconv.Itoa(int(seconds)+1))
	//@ The status tells the program what happened.
	http.Error(w, "too many requests", http.StatusTooManyRequests)
}

// ask returns the status and the waiting time that the server names.
func ask(address, who string) (int, time.Duration, error) {
	request, err := http.NewRequest("GET", address, nil)
	if err != nil {
		return 0, 0, err
	}
	request.Header.Set("X-Api-Key", who)
	answer, err := http.DefaultClient.Do(request)
	if err != nil {
		return 0, 0, err
	}
	defer answer.Body.Close()
	if answer.StatusCode == http.StatusOK {
		return answer.StatusCode, 0, nil
	}
	seconds, err := strconv.Atoi(answer.Header.Get("Retry-After"))
	return answer.StatusCode, time.Duration(seconds) * time.Second, err
}

func client(address, who string, patient bool) {
	good, refused := 0, 0
	start := time.Now()
	for good < 10 {
		status, wait, err := ask(address, who)
		if err != nil {
			log.Fatal(err)
		}
		if status == http.StatusOK {
			good++
			continue
		}
		refused++
		//@ The only difference between the two clients.
		if !patient {
			wait = 10 * time.Millisecond
		}
		time.Sleep(wait)
	}
	shown := strconv.Itoa(refused)
	if !patient {
		shown = fmt.Sprintf("more than %d", refused/100*100)
	}
	seconds := math.Round(time.Since(start).Seconds())
	fmt.Printf("%-8s %d answers, refused %s times, finished after about %.0f s\n", who, good, shown, seconds)
}

func main() {
	port := os.Getenv("SD_HTTP_PORT")
	if port == "" {
		port = "8000"
	}
	listener, err := net.Listen("tcp", "127.0.0.1:"+port)
	if err != nil {
		log.Fatal(err)
	}
	server := &http.Server{Handler: &shop{buckets: map[string]bucket{}}}
	go server.Serve(listener)
	defer server.Close()
	address := "http://127.0.0.1:" + port + "/"
	client(address, "patient", true)
	client(address, "hasty", false)
}
