// 2.3 CDNs and the edge
// Program "cdn" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run cdn.go.

// A small edge server with a cache, in front of an origin. It obeys the Cache-Control header of the origin.
package main

import (
	"cmp"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"regexp"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

type Origin struct {
	mu      sync.Mutex
	menu    string
	version int
	asked   atomic.Int64 // requests that reached the origin
}

func (o *Origin) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	o.asked.Add(1)
	if r.URL.Path == "/account" {
		w.Header().Set("Cache-Control", "private, no-store")
		fmt.Fprint(w, "Asha, 3 orders")
		return
	}
	o.mu.Lock()
	defer o.mu.Unlock()
	tag := fmt.Sprintf(`"v%d"`, o.version)
	w.Header().Set("ETag", tag)
	w.Header().Set("Cache-Control", "max-age=1, stale-if-error=60")
	if r.Header.Get("If-None-Match") == tag { // the edge already has this version
		w.WriteHeader(http.StatusNotModified)
		return
	}
	fmt.Fprint(w, o.menu)
}

type entry struct {
	body, tag string
	maxAge    time.Duration
	time      time.Time
}

type Edge struct {
	origin string
	mu     sync.Mutex
	store  map[string]entry
}

var maxAge = regexp.MustCompile(`max-age=(\d+)`)

func reply(w http.ResponseWriter, status int, body, cache string) {
	w.Header().Set("X-Cache", cache)
	w.WriteHeader(status)
	fmt.Fprint(w, body)
}

func (e *Edge) save(path string, saved entry) {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.store[path] = saved
}

func (e *Edge) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	path := r.URL.Path
	e.mu.Lock()
	saved, found := e.store[path]
	e.mu.Unlock()
	if found && time.Since(saved.time) < saved.maxAge {
		reply(w, 200, saved.body, "HIT")
		return
	}
	answer, body, err := ask(e.origin+path, saved.tag)
	if err != nil { // the origin is down
		if found {
			reply(w, 200, saved.body, "STALE")
		} else {
			reply(w, 502, "no answer from the origin", "ERROR")
		}
		return
	}
	if answer.StatusCode == http.StatusNotModified { // the copy is good again
		saved.time = time.Now()
		e.save(path, saved)
		reply(w, 200, saved.body, "REVALIDATED")
		return
	}
	rules := answer.Header.Get("Cache-Control")
	age := maxAge.FindStringSubmatch(rules)
	if age != nil && !strings.Contains(rules, "private") && !strings.Contains(rules, "no-store") {
		seconds, _ := strconv.Atoi(age[1]) // the pattern lets only digits through
		e.save(path, entry{body, answer.Header.Get("ETag"), time.Duration(seconds) * time.Second, time.Now()})
	}
	reply(w, 200, body, "MISS")
}

// ask sends a request, with the tag of a stored copy if there is one.
func ask(url, tag string) (*http.Response, string, error) {
	request, err := http.NewRequest("GET", url, nil)
	if err != nil {
		return nil, "", err
	}
	if tag != "" {
		request.Header.Set("If-None-Match", tag)
	}
	answer, err := http.DefaultClient.Do(request)
	if err != nil {
		return nil, "", err
	}
	defer answer.Body.Close()
	body, err := io.ReadAll(answer.Body)
	return answer, string(body), err
}

func serve(address string, handler http.Handler) *http.Server {
	listener, err := net.Listen("tcp", address)
	if err != nil {
		log.Fatal(err)
	}
	server := &http.Server{Handler: handler}
	go server.Serve(listener)
	return server
}

func main() {
	port, err := strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	if err != nil {
		log.Fatal(err)
	}
	edgeAddress, originAddress := fmt.Sprintf("127.0.0.1:%d", port), fmt.Sprintf("127.0.0.1:%d", port+100)
	origin := &Origin{menu: "soup 90, tea 20", version: 1}
	originServer := serve(originAddress, origin)
	serve(edgeAddress, &Edge{origin: "http://" + originAddress, store: map[string]entry{}})

	get := func(path string) {
		before := origin.asked.Load()
		answer, text, err := ask("http://"+edgeAddress+path, "")
		if err != nil {
			log.Fatal(err)
		}
		asked := "no "
		if origin.asked.Load() > before {
			asked = "yes"
		}
		fmt.Printf("  GET %-9s %d %-12s origin asked: %s  %s\n", path, answer.StatusCode, answer.Header.Get("X-Cache"), asked, text)
	}

	fmt.Println("the first two visitors")
	get("/menu")
	get("/menu")
	time.Sleep(1100 * time.Millisecond)
	fmt.Println("after the copy is too old")
	get("/menu")
	get("/menu")
	origin.mu.Lock()
	origin.menu, origin.version = "soup 95, tea 20", 2
	origin.mu.Unlock()
	fmt.Println("the menu has changed at the origin")
	get("/menu")
	time.Sleep(1100 * time.Millisecond)
	fmt.Println("a second later")
	get("/menu")
	fmt.Println("a private page, twice")
	get("/account")
	get("/account")
	originServer.Close()
	time.Sleep(1100 * time.Millisecond)
	fmt.Println("the origin is down")
	get("/menu")
	get("/account")
}
