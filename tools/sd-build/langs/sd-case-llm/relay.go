//@note In Go a request carries a context. When the reader leaves, the server cancels the context of that request, and because the gateway asks the model with the same context, the line to the model is closed too. That is the usual way in Go to pass on that nobody waits any more.
//@varies The times differ a little. The context is cancelled as soon as the reader closes the line, so the model stops after 5 or 6 words in place of the 9 of the Python program, which notices it only when writing fails.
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
			//@ One word every 20 milliseconds.
			time.Sleep(20 * time.Millisecond)
			if n == ask.BreaksAt {
				panic(http.ErrAbortHandler) // the machine is gone in the middle of a sentence
			}
			//@ The context has an error when nobody listens any more.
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
	//@ The context of the reader. When the reader leaves, it hangs up on the model.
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
	//@ Wait for the beginning at most 0.4 seconds.
	patience := time.AfterFunc(400*time.Millisecond, hangUp) // then try the next one
	answer, err := post(ctx, m.url, ask)
	if err != nil {
		return false
	}
	defer answer.Body.Close()
	last := ""
	for event := range events(answer) {
		if last == "" {
			//@ The first word is here. Until this line another model could be asked.
			patience.Stop()
			begin(w)
			send(w, "model", map[string]any{"name": m.name, "tried": tried})
		}
		last = event.Kind
		//@ Every word is passed on at once. Sending to a reader who has left does nothing.
		send(w, event.Kind, event.Data)
	}
	if last == "" {
		return false
	}
	if last != "end" {
		//@ The answer broke off. The status 200 was sent long ago, so an event must say it.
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
	//@ From now on the healthy model is asked first.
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
