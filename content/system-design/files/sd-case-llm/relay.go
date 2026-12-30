// 8.12 Design an LLM gateway and the path to the GPU
// Program "relay" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run relay.go.

// A gateway that passes on words while they are made. Three fake models on real sockets: one refuses, one hangs, one works.
package main

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"iter"
	"log"
	"net/http"
	"net/http/httptest"
	"slices"
	"strings"
	"sync"
	"time"
)

type Ask struct {
	ID          string
	Words       int
	BreaksAt    int
	LeavesAfter int
	KeepAsking  bool // the gateway does not tell the model that the reader has left
}

type Event struct {
	Kind string
	Data json.RawMessage
}

type Model struct{ name, url string }

var (
	made   sync.Map // how many words each request cost at the model
	models []Model
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

// body reads the whole question. Only after its end does the server watch whether the reader leaves.
func body(r *http.Request) (ask Ask, err error) {
	text, err := io.ReadAll(r.Body)
	if err == nil {
		err = json.Unmarshal(text, &ask)
	}
	return ask, err
}

func begin(w http.ResponseWriter) {
	w.Header().Set("Content-Type", "text/event-stream")
	w.WriteHeader(http.StatusOK)
}

func send(w http.ResponseWriter, kind string, data any) error {
	if _, err := fmt.Fprintf(w, "event: %s\ndata: %s\n\n", kind, must(json.Marshal(data))); err != nil {
		return err
	}
	return http.NewResponseController(w).Flush()
}

// model writes a word every 20 ms.
func model(name string) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		ask, err := body(r)
		if err != nil || name == "refuses" {
			w.WriteHeader(http.StatusServiceUnavailable)
			return
		}
		if name == "hangs" {
			time.Sleep(1500 * time.Millisecond)
			panic(http.ErrAbortHandler) // close the line without an answer
		}
		begin(w)
		for n := 1; n <= ask.Words; n++ {
			time.Sleep(20 * time.Millisecond)
			if n == ask.BreaksAt {
				panic(http.ErrAbortHandler) // the machine is gone in the middle of a sentence
			}
			if r.Context().Err() != nil {
				return
			}
			made.Store(ask.ID, n)
			send(w, "word", fmt.Sprintf("w%d", n))
		}
		send(w, "end", map[string]int{"words": ask.Words})
	}
}

// events reads the events of one answer, one after the other.
func events(answer *http.Response) iter.Seq[Event] {
	return func(yield func(Event) bool) {
		kind := ""
		for lines := bufio.NewScanner(answer.Body); lines.Scan(); {
			name, value, _ := strings.Cut(lines.Text(), ": ")
			if name == "event" {
				kind = value
			} else if name == "data" && !yield(Event{kind, json.RawMessage(value)}) {
				return
			}
		}
	}
}

func post(ctx context.Context, url string, ask Ask) (*http.Response, error) {
	request, err := http.NewRequestWithContext(ctx, "POST", url, bytes.NewReader(must(json.Marshal(ask))))
	if err != nil {
		return nil, err
	}
	answer, err := http.DefaultClient.Do(request)
	if err == nil && answer.StatusCode != http.StatusOK {
		answer.Body.Close()
		return nil, errors.New(answer.Status)
	}
	return answer, err
}

func gateway(w http.ResponseWriter, r *http.Request) {
	ask, err := body(r)
	if err != nil {
		http.Error(w, err.Error(), http.StatusBadRequest)
		return
	}
	ctx := r.Context()
	if ask.KeepAsking {
		ctx = context.WithoutCancel(ctx) // so the model never hears that the reader has left
	}
	tried := []string{}
	for _, m := range models {
		if passOn(ctx, w, ask, m, tried) {
			return
		}
		tried = append(tried, m.name)
	}
	w.WriteHeader(http.StatusServiceUnavailable)
}

// passOn returns false when the model did not begin in time, so that the next one can be asked.
func passOn(ctx context.Context, w http.ResponseWriter, ask Ask, m Model, tried []string) bool {
	ctx, hangUp := context.WithCancel(ctx)
	defer hangUp()
	patience := time.AfterFunc(400*time.Millisecond, hangUp) // then try the next one
	answer, err := post(ctx, m.url, ask)
	if err != nil {
		return false
	}
	defer answer.Body.Close()
	last := ""
	for event := range events(answer) {
		if last == "" {
			patience.Stop()
			begin(w)
			send(w, "model", map[string]any{"name": m.name, "tried": tried})
		}
		last = event.Kind
		send(w, event.Kind, event.Data)
	}
	if last == "" {
		return false
	}
	if last != "end" {
		send(w, "error", "the answer broke off, please ask again")
	}
	return true
}

func client(door string, ask Ask) (words int, first, whole float64) {
	start := time.Now()
	ctx, leave := context.WithCancel(context.Background())
	defer leave()
	answer := must(post(ctx, door, ask))
	defer answer.Body.Close()
	for event := range events(answer) {
		switch event.Kind {
		case "model":
			var by struct {
				Name  string
				Tried json.RawMessage
			}
			must(0, json.Unmarshal(event.Data, &by))
			fmt.Printf("  answered by %s, tried before: %s\n", by.Name, by.Tried)
		case "word":
			if words++; words == 1 {
				first = time.Since(start).Seconds()
			}
		default:
			fmt.Printf("  %s: %s\n", event.Kind, event.Data)
		}
		if words > 0 && words == ask.LeavesAfter {
			fmt.Println("  the reader closes the window after", words, "words")
			leave() // closes the line in the middle of the answer
			break
		}
	}
	return words, first, time.Since(start).Seconds()
}

func main() {
	for _, name := range []string{"refuses", "hangs", "works"} {
		models = append(models, Model{name, httptest.NewServer(model(name)).URL})
	}
	door := httptest.NewServer(http.HandlerFunc(gateway)).URL

	fmt.Println("a long answer")
	words, first, whole := client(door, Ask{ID: "long", Words: 100})
	fmt.Printf("  first word after %.1f s, all %d words after %.1f s\n", first, words, whole)
	slices.Reverse(models) // the gateway has learned who works
	fmt.Println("the same, asked again")
	words, first, whole = client(door, Ask{ID: "again", Words: 100})
	fmt.Printf("  first word after %.2f s, all %d words after %.1f s\n", first, words, whole)
	for _, keepAsking := range []bool{true, false} {
		what := "and the model is stopped"
		if keepAsking {
			what = "and nobody tells the model"
		}
		fmt.Println("a reader who leaves,", what)
		id := fmt.Sprintf("left %t", keepAsking)
		client(door, Ask{ID: id, Words: 100, LeavesAfter: 5, KeepAsking: keepAsking})
		time.Sleep(2600 * time.Millisecond)
		count, _ := made.Load(id)
		fmt.Println("  words made by the model:", count)
	}
	fmt.Println("a machine that dies after 7 words")
	words, _, _ = client(door, Ask{ID: "broken", Words: 100, BreaksAt: 8})
	fmt.Println("  words that the reader got:", words)
}
