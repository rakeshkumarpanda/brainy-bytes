//@note The method Subscribe of go-redis opens a line of its own for each gateway, and Receive waits until Redis has confirmed the subscription. A key that has ended is nil in the answer of MGet.
// Finding the phones of a group on a real Redis: a table of sessions, one call for each gateway, and a gateway that dies.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"strings"
	"time"

	"github.com/redis/go-redis/v9"
)

type member struct {
	user, gate string
	offline    bool
}

var (
	ctx     = context.Background()
	r       *redis.Client
	gates   = []string{"g1", "g2", "g3", "g4"}
	members []member
	chat    []string // the log of the chat, stored once
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect(user, gate string) {
	//@ A session ends after 400 ms unless it is renewed. In real life it would be about a minute.
	must(r.Set(ctx, "where:"+user, gate, 400*time.Millisecond).Err()) // a session is a promise with an end
}

func send(text string) {
	chat = append(chat, text)
	keys := make([]string, len(members))
	for i, m := range members {
		keys[i] = "where:" + m.user
	}
	//@ The sessions of all members are fetched in one question.
	where, err := r.MGet(ctx, keys...).Result() // one question for all members
	must(err)
	byGate, asleep := map[any]int{}, 0
	for _, gate := range where {
		if gate == nil {
			asleep++
		} else {
			byGate[gate]++
		}
	}
	reached := 0
	for _, gate := range gates {
		users := byGate[gate]
		if users == 0 {
			continue
		}
		//@ The answer is the number of listeners. Zero means that the gateway is gone.
		listeners, err := r.Publish(ctx, gate, fmt.Sprintf("%d|%s|%d", len(chat), text, users)).Result()
		must(err)
		if listeners > 0 { // how many gateways listened: 1 or 0
			reached += users
		} else {
			fmt.Printf("    nobody listens on %s: %d phones wait for their next connection\n", gate, users)
		}
	}
	fmt.Printf("  no. %d: 1 write, %d calls, %d phones reached, %d get a push\n", len(chat), len(byGate), reached, asleep)
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	r = redis.NewClient(options)
	defer r.Close()

	lines := map[string]*redis.PubSub{}
	for _, gate := range gates {
		lines[gate] = r.Subscribe(ctx, gate)
		_, err := lines[gate].Receive(ctx)
		must(err)
	}
	for i := 1; i <= 200; i++ { // 200 members on 4 gateways
		m := member{fmt.Sprintf("u%d", i), gates[i%4], i%5 == 0}
		members = append(members, m)
		if !m.offline {
			connect(m.user, m.gate)
		}
	}

	fmt.Println("all four gateways are up")
	send("Dinner at eight?")
	fmt.Println("gateway 2 dies, and its sessions are still in the table")
	//@ Gateway 2 dies. Its sessions stay in the table for a moment.
	must(lines["g2"].Close())
	time.Sleep(50 * time.Millisecond)
	send("Or at nine?")
	fmt.Println("a moment later the old sessions have ended, and the living gateways have renewed theirs")
	time.Sleep(450 * time.Millisecond)
	for _, m := range members {
		if !m.offline && m.gate != "g2" {
			connect(m.user, m.gate)
		}
	}
	send("Fine, nine.")
	fmt.Println("the phones of gateway 2 connect to gateway 3 and ask for everything after no. 1")
	back := 0
	for _, m := range members {
		if !m.offline && m.gate == "g2" {
			//@ The phones come back on another gateway, with the last number that they have.
			connect(m.user, "g3")
			back++
		}
	}
	fmt.Printf("  %d phones get [%s]\n", back, strings.Join(chat[1:], ", "))
	send("See you!")
}
