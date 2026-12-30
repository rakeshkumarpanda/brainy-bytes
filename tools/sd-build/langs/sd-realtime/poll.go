//@note The usual way to wake many goroutines at once is a channel that gets closed. A select waits for that channel or for the end of the time, whichever comes first. The request takes the channel under the same lock under which it looks at the list, so no news can slip in between.
// Three pieces of news in three seconds. A client that asks every half second against one whose question stays open.
package main

import (
	"encoding/json"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"strconv"
	"strings"
	"sync"
	"time"
)

type News struct {
	Text string    `json:"text"`
	At   time.Time `json:"at"`
}

type API struct {
	mu       sync.Mutex
	news     []News
	arrived  chan struct{} // gets closed when something new arrives
	requests int
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// after gives everything that is newer, and the channel to wait for more.
func (a *API) after(number int) ([]News, <-chan struct{}) {
	a.mu.Lock()
	defer a.mu.Unlock()
	return append([]News{}, a.news[min(number, len(a.news)):]...), a.arrived
}

func (a *API) add(text string) {
	a.mu.Lock()
	defer a.mu.Unlock()
	a.news = append(a.news, News{text, time.Now()})
	//@ Whoever adds news wakes all waiting requests.
	close(a.arrived) // wake every open question
	a.arrived = make(chan struct{})
}

func (a *API) ServeHTTP(w http.ResponseWriter, r *http.Request) { // /news?after=2&wait=10
	number, err1 := strconv.Atoi(r.FormValue("after"))
	wait, err2 := strconv.Atoi(r.FormValue("wait"))
	if err1 != nil || err2 != nil {
		http.Error(w, "after and wait must be numbers", http.StatusBadRequest)
		return
	}
	a.mu.Lock()
	a.requests++
	a.mu.Unlock()
	fresh, arrived := a.after(number)
	if len(fresh) == 0 && wait > 0 { // wait=0 answers at once
		//@ The heart of long polling. The request sleeps here until there is something newer or the time is over. With wait=0 it does not sleep at all.
		select {
		case <-arrived:
			fresh, _ = a.after(number)
		case <-time.After(time.Duration(wait) * time.Second):
		}
	}
	must(json.NewEncoder(w).Encode(fresh))
}

func (a *API) write() { // something happens after 0.7, 1.3 and 2.8 seconds
	for _, step := range []struct {
		pause time.Duration
		text  string
	}{{700, "goal"}, {600, "goal"}, {1500, "end"}} {
		time.Sleep(step.pause * time.Millisecond)
		a.add(step.text)
	}
}

func (a *API) read(address, name string, pause time.Duration, wait int) {
	a.mu.Lock()
	a.news, a.requests = nil, 0
	a.mu.Unlock()
	seen, delays := 0, []string{}
	go a.write()
	for seen < 3 {
		//@ The client says what it knows already, so nothing is lost between two requests.
		answer, err := http.Get(fmt.Sprintf("http://%s/news?after=%d&wait=%d", address, seen, wait))
		must(err)
		var fresh []News
		must(json.NewDecoder(answer.Body).Decode(&fresh))
		must(answer.Body.Close())
		for _, n := range fresh {
			delays = append(delays, fmt.Sprintf("%.1f", time.Since(n.At).Seconds()))
		}
		seen += len(fresh)
		time.Sleep(pause)
	}
	a.mu.Lock()
	defer a.mu.Unlock()
	fmt.Printf("%-16s about %2d requests, the news arrived [%s] s late\n", name, a.requests, strings.Join(delays, ", "))
}

func main() {
	port := os.Getenv("SD_HTTP_PORT")
	if port == "" {
		port = "8601"
	}
	listener, err := net.Listen("tcp", "127.0.0.1:"+port)
	must(err)
	api := &API{arrived: make(chan struct{})}
	server := &http.Server{Handler: api}
	go server.Serve(listener)
	defer server.Close()
	address := listener.Addr().String()
	api.read(address, "ask every 0.5 s", 500*time.Millisecond, 0)
	api.read(address, "ask every 0.1 s", 100*time.Millisecond, 0)
	api.read(address, "long polling", 0, 10)
}
