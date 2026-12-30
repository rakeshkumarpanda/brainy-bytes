//@note Everything is net/http from the standard library. Each request runs in a goroutine of its own, so a lock guards the list of the spans.
// Three small services on real sockets. Each one passes on the header traceparent and reports its own span.
package main

import (
	"cmp"
	"crypto/rand"
	"encoding/hex"
	"fmt"
	"io"
	"log"
	"math"
	"net"
	"net/http"
	"os"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"
)

//@ The form of the header, written as a pattern. Anything else is ignored.
var form = regexp.MustCompile(`^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$`)

type span struct {
	trace, id, parent, name string
	start                   time.Time
	took                    time.Duration
}

type store struct { // stands for the store of the tracing system
	mu    sync.Mutex
	spans []span
}

func (s *store) add(one span) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.spans = append(s.spans, one)
}

func (s *store) takeAll() []span {
	s.mu.Lock()
	defer s.mu.Unlock()
	spans := s.spans
	s.spans = nil
	return spans
}

type service struct {
	name    string
	address string
	work    time.Duration
	calls   []string // the addresses of the services that it needs
	store   *store
}

func random(bytes int) string {
	id := make([]byte, bytes)
	rand.Read(id)
	return hex.EncodeToString(id)
}

func (s *service) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	trace, parent, flags := random(16), "", "01"
	//@ Keep the trace id of the caller, or invent one at the beginning of the journey.
	if found := form.FindStringSubmatch(r.Header.Get("traceparent")); found != nil {
		trace, parent, flags = found[1], found[2], found[3]
	}
	//@ A new span id for the work of this service.
	me, start := random(8), time.Now()
	time.Sleep(s.work)
	for _, other := range s.calls { // one after the other
		//@ Pass it on, with the own span id as the parent of the next one.
		if err := get(other, fmt.Sprintf("00-%s-%s-%s", trace, me, flags)); err != nil {
			http.Error(w, err.Error(), http.StatusBadGateway)
			return
		}
	}
	//@ The report. It is sent when the work is done, so the last service reports first.
	s.store.add(span{trace, me, parent, s.name, start, time.Since(start)})
}

func get(address, traceparent string) error {
	request, err := http.NewRequest("GET", "http://"+address+"/", nil)
	if err != nil {
		return err
	}
	if traceparent != "" {
		request.Header.Set("traceparent", traceparent)
	}
	answer, err := http.DefaultClient.Do(request)
	if err != nil {
		return err
	}
	defer answer.Body.Close()
	_, err = io.Copy(io.Discard, answer.Body)
	return err
}

func tens(d time.Duration) float64 {
	return math.Round(d.Seconds()*100) * 10
}

//@ The tree is built from the field parent alone.
func show(spans []span, parent string, depth int, zero time.Time) {
	for _, s := range spans {
		if s.parent == parent {
			name := strings.Repeat("  ", depth) + s.name
			fmt.Printf("%-16s starts at %3.0f ms, takes about %3.0f ms\n", name, tens(s.start.Sub(zero)), tens(s.took))
			show(spans, s.id, depth+1, zero)
		}
	}
}

func traces(spans []span) []string {
	var ids []string
	for _, s := range spans {
		if !slices.Contains(ids, s.trace) {
			ids = append(ids, s.trace)
		}
	}
	return ids
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func main() {
	port, err := strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	must(err)
	address := func(offset int) string { return fmt.Sprintf("127.0.0.1:%d", port+offset) }
	collected := &store{}
	for _, s := range []*service{
		{"gateway", address(0), 20 * time.Millisecond, []string{address(1)}, collected},
		{"orders", address(1), 30 * time.Millisecond, []string{address(2), address(3)}, collected},
		{"stock", address(2), 40 * time.Millisecond, nil, collected},
		{"payment", address(3), 160 * time.Millisecond, nil, collected},
	} {
		listener, err := net.Listen("tcp", s.address)
		must(err)
		go http.Serve(listener, s)
	}

	must(get(address(0), ""))
	spans := collected.takeAll()
	var names []string
	for _, s := range spans {
		names = append(names, s.name)
	}
	fmt.Println("spans reported:", names)
	fmt.Println("different trace ids:", len(traces(spans)))
	slices.SortFunc(spans, func(a, b span) int { return a.start.Compare(b.start) })
	show(spans, "", 0, spans[0].start)

	must(get(address(0), "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"))
	fmt.Println("a caller with a trace of its own:", traces(collected.takeAll()))
	must(get(address(0), "00-"+strings.Repeat("Z", 32)+"-00f067aa0ba902b7-01"))
	ids := traces(collected.takeAll())
	fmt.Println("a broken header: trace id starts anew:", len(ids) == 1 && !strings.Contains(ids[0], "Z"))
}
