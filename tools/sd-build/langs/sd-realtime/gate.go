//@note A channel with three places is the outbox of a line. A select with a default branch puts a message in if there is room and never waits.
// Two gateways, four people, one Redis between them. A message must find people who are connected somewhere else.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"os"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/redis/go-redis/v9"
)

type Message struct {
	From string `json:"from"`
	Text string `json:"text"`
}

// Person stands for one open WebSocket. inbox is what the gateway still has to send on this line.
type Person struct {
	name, room string
	slow       bool
	inbox      chan string
	closed     atomic.Bool
	mu         sync.Mutex
	got        []string
}

func NewPerson(name, room string, slow bool) *Person {
	//@ The limit for each line. Without it, one slow phone could fill the memory of the whole gateway.
	return &Person{name: name, room: "room:" + room, slow: slow, inbox: make(chan string, 3)}
}

func (p *Person) deliver() {
	for data := range p.inbox {
		var m Message
		must(json.Unmarshal([]byte(data), &m))
		p.mu.Lock()
		p.got = append(p.got, m.Text)
		p.mu.Unlock()
		if p.slow {
			time.Sleep(time.Minute)
		}
	}
}

type Gateway struct {
	redis *redis.Client
	bus   *redis.PubSub
	rooms map[string][]*Person
	heard atomic.Int32
}

func NewGateway(ctx context.Context, options *redis.Options) *Gateway {
	client := redis.NewClient(options)
	return &Gateway{redis: client, bus: client.Subscribe(ctx), rooms: map[string][]*Person{}}
}

func (g *Gateway) join(ctx context.Context, person *Person) {
	if g.rooms[person.room] == nil { // the first one of this room on this gateway
		//@ Only once for each room, not for each person.
		must(g.bus.Subscribe(ctx, person.room))
	}
	g.rooms[person.room] = append(g.rooms[person.room], person)
	go person.deliver()
}

func (g *Gateway) say(ctx context.Context, who *Person, text string) int64 { // any gateway can accept a message
	data, err := json.Marshal(Message{who.name, text})
	must(err)
	//@ Redis answers with the number of gateways that got a copy.
	copies, err := g.redis.Publish(ctx, who.room, data).Result()
	must(err)
	return copies
}

func (g *Gateway) listen() {
	for event := range g.bus.Channel() {
		g.heard.Add(1)
		for _, person := range g.rooms[event.Channel] {
			select {
			case person.inbox <- event.Payload:
			//@ The decision about slow clients: close the line. The client will come back and ask for what it missed.
			default: // this line cannot keep up
				person.closed.Store(true)
			}
		}
	}
}

func (g *Gateway) stop() {
	must(g.bus.Close())
	must(g.redis.Close())
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func main() {
	url := os.Getenv("SD_REDIS_URL")
	if url == "" {
		url = "redis://127.0.0.1:6379/0"
	}
	options, err := redis.ParseURL(url)
	must(err)
	ctx := context.Background()
	one, two := NewGateway(ctx, options), NewGateway(ctx, options)
	defer one.stop()
	defer two.stop()
	asha, ben := NewPerson("Asha", "tea", false), NewPerson("Ben", "tea", false)
	carl, dev := NewPerson("Carl", "tea", true), NewPerson("Dev", "chess", false)
	one.join(ctx, asha)
	two.join(ctx, ben)
	two.join(ctx, carl)
	one.join(ctx, dev)
	go one.listen()
	go two.listen()
	time.Sleep(200 * time.Millisecond)
	fmt.Println("Asha says hello in room tea, gateways that listen there:", one.say(ctx, asha, "hello"))
	fmt.Println("Dev says check in room chess, gateways that listen there:", one.say(ctx, dev, "check"))
	time.Sleep(200 * time.Millisecond)
	fmt.Println("gateway 1 heard", one.heard.Load(), "messages, gateway 2 heard", two.heard.Load())
	for i := 1; i < 6; i++ {
		one.say(ctx, asha, fmt.Sprintf("message %d", i))
		time.Sleep(20 * time.Millisecond)
	}
	time.Sleep(200 * time.Millisecond)
	for _, p := range []*Person{asha, ben, carl, dev} {
		state := "open  "
		if p.closed.Load() {
			state = "CLOSED"
		}
		p.mu.Lock()
		fmt.Printf("%-5s %s got [%s]\n", p.name, state, strings.Join(p.got, ", "))
		p.mu.Unlock()
	}
}
