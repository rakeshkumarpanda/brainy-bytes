//@note One client per server is enough in Go, because it connects again by itself. Normally it also asks a second and a third time, and MaxRetries -1 switches that off, so a dead server is asked only once.
// The lock on five independent Redis servers, step by step, and two bad days.
package main

import (
	"cmp"
	"context"
	"crypto/rand"
	"fmt"
	"log"
	"os"
	"os/exec"
	"slices"
	"strconv"
	"strings"
	"time"

	"github.com/redis/go-redis/v9"
)

type server struct {
	port    int
	process *exec.Cmd
	*redis.Client
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

var ctx = context.Background()

func (s *server) start() {
	s.process = exec.Command("redis-server", "--port", strconv.Itoa(s.port), "--save", "", "--loglevel", "warning")
	must(s.process.Start())
	for s.Ping(ctx).Err() != nil {
		time.Sleep(20 * time.Millisecond)
	}
}

func (s *server) stop() {
	must(s.process.Process.Kill())
	s.process.Wait() // the error only says that the process was killed
}

// list writes [1, 2, 3] as in the text of the lesson.
func list(numbers []int) string {
	return strings.ReplaceAll(fmt.Sprint(numbers), " ", ", ")
}

// lock does steps 1 to 5: note the time, ask all, count, subtract the time that is gone, give back on failure.
//@ The five steps from the documentation, one server after the other to keep it readable.
func lock(servers []*server, name string, ttl time.Duration, unreachable ...int) bool {
	secret, begin := name+"-"+rand.Text(), time.Now()
	var got []int
	for i, s := range servers {
		if slices.Contains(unreachable, i+1) {
			continue
		}
		if ok, err := s.SetNX(ctx, "room", secret, ttl).Result(); err == nil && ok {
			got = append(got, i+1)
		}
	}
	//@ What is left of the life of the lock, minus one percent and 2 ms for the drift of the clocks.
	left := ttl - time.Since(begin) - (ttl/100 + 2*time.Millisecond)
	if len(got) >= 3 && left > 0 {
		fmt.Printf("   %s holds the lock with servers %s\n", name, list(got))
		return true
	}
	for _, s := range servers {
		//@ Give back only what is ours. In production this check and the delete must be one step.
		if value, err := s.Get(ctx, "room").Result(); err == nil && value == secret {
			s.Del(ctx, "room") // if this fails, the key still ends by itself
		}
	}
	fmt.Printf("   %s gets only servers %s and gives them back\n", name, list(got))
	return false
}

func fresh(servers []*server) {
	for _, s := range servers {
		must(s.FlushAll(ctx).Err())
	}
}

func main() {
	base, err := strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8500"))
	must(err)
	redis.SetLogger(silent{}) // the client would write a line for every dead server
	const limit = 50 * time.Millisecond
	var servers []*server
	for port := base + 1; port <= base+5; port++ {
		s := &server{port: port}
		s.Client = redis.NewClient(&redis.Options{
			Addr:        fmt.Sprintf("127.0.0.1:%d", port),
			DialTimeout: limit, ReadTimeout: limit, // a server that needs longer counts as dead
			MaxRetries: -1, DialerRetries: 1,
		})
		s.start()
		defer func() { s.process.Process.Kill() }()
		servers = append(servers, s)
	}
	const long, short = 10 * time.Second, time.Second

	fmt.Println("a good day")
	lock(servers, "Asha", long)
	lock(servers, "Bilal", long)

	fmt.Println("two servers are dead")
	fresh(servers)
	servers[3].stop()
	servers[4].stop()
	lock(servers, "Asha", long)
	servers[3].start()
	servers[4].start()

	fmt.Println("Asha cannot reach 4 and 5, and server 3 restarts without a disk")
	fresh(servers)
	lock(servers, "Asha", long, 4, 5)
	servers[2].stop()
	servers[2].start()
	lock(servers, "Bilal", long)

	fmt.Println("the same, but server 3 stays away until every old lock is over")
	fresh(servers)
	//@ A short life, so that we can wait for its end.
	lock(servers, "Asha", short, 4, 5)
	servers[2].stop()
	lock(servers, "Bilal", short)
	time.Sleep(short)
	servers[2].start()
	lock(servers, "Bilal", short)
}

type silent struct{}

func (silent) Printf(context.Context, string, ...any) {}
