//@note The number of a stream entry is a text such as 4-0. The function number reads the part before the dash. The script runs inside Redis, so it is the same text in every language.
// Numbers and a short memory: a client that was away for a moment gets exactly what it missed.
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"strconv"
	"strings"

	"github.com/redis/go-redis/v9"
)

//@ The drawer holds five events. Real systems choose some minutes.
const keep = 5 // the memory for each user: the last 5 events

//@ INCR gives the next number of this user, and XADD stores the event under it.
var add = redis.NewScript(`
local n = redis.call('INCR', KEYS[1])                          -- the next number of this user
redis.call('XADD', KEYS[2], 'MAXLEN', ARGV[2], n .. '-0', 'text', ARGV[1])
return n
`)

type Event struct {
	number int
	text   string
}

func (e Event) String() string { return fmt.Sprintf("(%d, '%s')", e.number, e.text) }

type Memory struct {
	ctx   context.Context
	redis *redis.Client
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func (m Memory) push(user, text string) {
	must(add.Run(m.ctx, m.redis, []string{"seq:" + user, "events:" + user}, text, keep).Err())
}

// events gives the events of a user from this place in the stream on.
func (m Memory) events(user, from string) []Event {
	entries, err := m.redis.XRange(m.ctx, "events:"+user, from, "+").Result()
	must(err)
	events := []Event{}
	for _, entry := range entries {
		text, _, _ := strings.Cut(entry.ID, "-")
		number, err := strconv.Atoi(text)
		must(err)
		events = append(events, Event{number, fmt.Sprint(entry.Values["text"])})
	}
	return events
}

func (m Memory) resume(user string, last int) (string, []Event) {
	newest, err := m.redis.Get(m.ctx, "seq:"+user).Int()
	if err != nil && !errors.Is(err, redis.Nil) { // a user without events has the number 0
		log.Fatal(err)
	}
	//@ The client knows more than we do. That happens when the server has lost its data and began to count again.
	if last > newest {
		return "unknown number, load everything", []Event{}
	}
	oldest := m.events(user, "-")
	//@ The first one she needs is older than the oldest we have.
	if last < newest && oldest[0].number > last+1 {
		return "too long away, load everything", []Event{}
	}
	//@ The round bracket means: greater than this number, without it.
	return "resumed", m.events(user, fmt.Sprintf("(%d-0", last)) // everything after the last number
}

func main() {
	url := os.Getenv("SD_REDIS_URL")
	if url == "" {
		url = "redis://127.0.0.1:6379/0"
	}
	options, err := redis.ParseURL(url)
	must(err)
	m := Memory{context.Background(), redis.NewClient(options)}
	defer m.redis.Close()
	show := func(title string, last int) {
		verdict, missed := m.resume("asha", last)
		fmt.Println(title, verdict, missed)
	}

	for _, text := range []string{"hello", "are you there", "see you at 8"} {
		m.push("asha", text)
	}
	fmt.Println("Asha has seen up to number 3, then her line breaks")
	for _, text := range []string{"bring tea", "and cups"} {
		m.push("asha", text)
	}
	show("back after a short tunnel:", 3)
	show("nothing was missed:       ", 5)
	for i := 6; i < 13; i++ {
		m.push("asha", fmt.Sprintf("message %d", i))
	}
	show("back after a long flight: ", 5)
	fmt.Print("events in memory:")
	for _, e := range m.events("asha", "-") {
		fmt.Print(" ", e.number)
	}
	fmt.Println()
	show("a number from nowhere:    ", 99)
}
