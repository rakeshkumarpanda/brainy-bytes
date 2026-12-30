// 8.1 URL shortener and pastebin
// Program "redirect" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run redirect.go.

// A real little server that answers with 301 or 302, and a browser that remembers what it is allowed to remember.
package main

import (
	"cmp"
	"fmt"
	"log"
	"math"
	"net"
	"net/http"
	"os"
	"strconv"
	"strings"
	"sync/atomic"
)

type link struct {
	path   string
	status int
	cache  string // empty means: no such header
}

var links = []link{{"/a", 301, ""}, {"/b", 302, ""}, {"/c", 302, "private, max-age=90"}}

var (
	target atomic.Value // the page behind the links, a string
	seen   atomic.Int32 // the clicks that reached the server
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func (l link) ServeHTTP(w http.ResponseWriter, _ *http.Request) {
	seen.Add(1)
	w.Header().Set("Location", target.Load().(string))
	if l.cache != "" {
		w.Header().Set("Cache-Control", l.cache)
	}
	w.WriteHeader(l.status)
}

type entry struct {
	place string
	until int
}

type browser struct {
	address string
	memory  map[string]entry
}

func (b *browser) click(path string, second int) (place, how string) {
	if known, ok := b.memory[path]; ok && second < known.until {
		return known.place, "from memory"
	}
	request, err := http.NewRequest("GET", b.address+path, nil)
	must(err)
	answer, err := http.DefaultTransport.RoundTrip(request)
	must(err)
	defer answer.Body.Close()
	place = answer.Header.Get("Location")
	if _, age, ok := strings.Cut(answer.Header.Get("Cache-Control"), "max-age="); ok {
		seconds, err := strconv.Atoi(age)
		must(err)
		b.memory[path] = entry{place, second + seconds}
	} else if answer.StatusCode == 301 { // 301 may be kept without being asked to, 302 may not
		b.memory[path] = entry{place, math.MaxInt}
	}
	return place, fmt.Sprintf("asked, %d", answer.StatusCode)
}

func main() {
	router := http.NewServeMux()
	for _, l := range links {
		router.Handle(l.path, l)
	}
	listener, err := net.Listen("tcp", "127.0.0.1:"+cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	must(err)
	server := &http.Server{Handler: router}
	go server.Serve(listener)
	defer server.Close()

	for _, l := range links {
		b := &browser{"http://" + listener.Addr().String(), map[string]entry{}}
		wrong := 0
		target.Store("/old")
		seen.Store(0)
		fmt.Printf("%s (%d, %s)\n", l.path, l.status, cmp.Or(l.cache, "nil"))
		for n := range 6 { // one click each minute, the link is changed after the third
			if n == 3 {
				target.Store("/new")
			}
			place, how := b.click(l.path, n*60)
			warning := ""
			if place != target.Load() {
				wrong++
				warning = "   WRONG PAGE"
			}
			fmt.Printf("   %3d s  %-12s goes to %s%s\n", n*60, how, place, warning)
		}
		fmt.Printf("   the server counted %d of 6 clicks, %d went to the wrong page\n", seen.Load(), wrong)
	}
}
