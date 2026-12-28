//@note The proxy uses one goroutine for each direction of a connection, and the two clients are goroutines as well. The state of the line is atomic, because the proxy reads it while the program changes it.
// A tiny test in the style of Jepsen: real Redis servers, a slow line between them, and a check of the recorded history.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"net"
	"os"
	"os/exec"
	"slices"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/redis/go-redis/v9"
)

const ms = time.Millisecond

var (
	ctx   = context.Background()
	delay atomic.Int64 // ms on the line between the two servers
	cut   atomic.Bool
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func start(port int, more ...string) (*exec.Cmd, *redis.Client) {
	args := append([]string{"--port", strconv.Itoa(port), "--save", "", "--loglevel", "warning"}, more...)
	server := exec.Command("redis-server", args...)
	must(server.Start())
	r := redis.NewClient(&redis.Options{Addr: fmt.Sprintf("127.0.0.1:%d", port)})
	for r.Ping(ctx).Err() != nil {
		time.Sleep(20 * ms) // not up yet
	}
	return server, r
}

// carry passes bytes on, late or not at all. This is our network.
//@ The network that we control. A delay, or a cut that keeps the bytes back.
func carry(from, to net.Conn) {
	defer to.Close()
	data := make([]byte, 65536)
	for {
		n, err := from.Read(data)
		if err != nil {
			return // the connection is gone, there is nothing left to carry
		}
		time.Sleep(time.Duration(delay.Load()) * ms)
		for cut.Load() {
			time.Sleep(10 * ms)
		}
		if _, err := to.Write(data[:n]); err != nil {
			return
		}
	}
}

func proxy(door net.Listener, target string) {
	for {
		a, err := door.Accept()
		if err != nil {
			return // the door was closed at the end of the program
		}
		b, err := net.Dial("tcp", target)
		must(err)
		go carry(a, b)
		go carry(b, a)
	}
}

type op struct {
	who, kind, value string
	start, end       int64
}

// linearizable says whether one order of the operations explains all the answers.
//@ The search from the lesson on linearizability, a little shorter.
func linearizable(todo []op, value string) bool {
	if len(todo) == 0 {
		return true
	}
	firstEnd := slices.MinFunc(todo, func(a, b op) int { return cmp.Compare(a.end, b.end) }).end
	for i, o := range todo {
		if o.start <= firstEnd && (o.kind == "write" || o.value == value) &&
			linearizable(slices.Concat(todo[:i], todo[i+1:]), o.value) {
			return true
		}
	}
	return false
}

// step is one thing that a client does: wait, then write the value, or read if there is no value.
type step struct {
	wait   time.Duration
	server *redis.Client
	write  string
}

func test(name string, first *redis.Client, readFrom [2]*redis.Client, pause time.Duration) {
	must(first.Set(ctx, "x", "0", 0).Err())
	//@ Both servers begin with the same value.
	must(first.Wait(ctx, 1, 3*time.Second).Err())
	var history []op
	var mu sync.Mutex // guards history
	begin := time.Now()

	client := func(who string, steps ...step) {
		for _, s := range steps {
			time.Sleep(s.wait)
			//@ The bar of an operation: from here until the answer is there.
			o := op{who: who, kind: "write", value: s.write, start: time.Since(begin).Milliseconds()}
			var err error
			if s.write != "" {
				err = s.server.Set(ctx, "x", s.write, 0).Err()
			} else {
				o.kind = "read"
				o.value, err = s.server.Get(ctx, "x").Result()
			}
			must(err)
			o.end = time.Since(begin).Milliseconds()
			mu.Lock()
			history = append(history, o)
			mu.Unlock()
		}
	}

	var clients sync.WaitGroup
	clients.Go(func() { client("writer", step{50 * ms, first, "1"}, step{300 * ms, first, "2"}) })
	clients.Go(func() {
		client("reader", step{100 * ms, readFrom[0], ""}, step{pause, readFrom[1], ""}, step{500 * ms, readFrom[1], ""})
	})
	clients.Wait()
	slices.SortFunc(history, func(a, b op) int { return cmp.Compare(a.start, b.start) })
	var told []string
	for _, o := range history {
		told = append(told, fmt.Sprintf("%s %ss %s", o.who, o.kind, o.value))
	}
	fmt.Printf("%s: %s\n", name, strings.Join(told, ", "))
	fmt.Println("   linearizable:", linearizable(history, "0"))
}

func main() {
	base, err := strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8500"))
	must(err)
	firstPort, secondPort, linePort := base+1, base+2, base+3

	p1, first := start(firstPort)
	defer p1.Process.Kill()
	door, err := net.Listen("tcp", fmt.Sprintf("127.0.0.1:%d", linePort))
	must(err)
	defer door.Close()
	go proxy(door, fmt.Sprintf("127.0.0.1:%d", firstPort))
	p2, second := start(secondPort, "--replicaof", "127.0.0.1", strconv.Itoa(linePort), "--repl-diskless-sync-delay", "0")
	defer p2.Process.Kill()
	for !strings.Contains(second.Info(ctx, "replication").Val(), "master_link_status:up") {
		time.Sleep(50 * ms)
	}

	delay.Store(150)
	test("all reads from the primary ", first, [2]*redis.Client{first, first}, 50*ms)
	test("reads from both servers    ", first, [2]*redis.Client{first, second}, 50*ms)

	must(first.Set(ctx, "n", 0, 0).Err())
	must(first.Wait(ctx, 1, 3*time.Second).Err())
	cut.Store(true) // the line breaks, and the primary goes on confirming
	confirmed := 0
	for n := 1; n <= 10; n++ {
		if first.RPush(ctx, "orders", n).Err() == nil {
			confirmed++
		}
	}
	//@ The failover. The old primary is not asked, because nobody can reach it.
	must(second.ReplicaOf(ctx, "NO", "ONE").Err()) // an operator, or a watchman, makes the replica the new primary
	kept, err := second.LRange(ctx, "orders", 0, -1).Result()
	must(err)
	fmt.Printf("failover during a cut: %d orders confirmed, %d on the new primary\n", confirmed, len(kept))
}
