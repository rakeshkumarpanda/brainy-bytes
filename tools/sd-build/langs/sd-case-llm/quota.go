//@note The twenty requests are goroutines, and go-redis gives each of them a connection from its pool. A channel that is closed lets all of them start at the same moment. The twenty lengths of the answers are written out. They are the ones that the Python program drew, so the numbers are the same.
// One team may use 30,000 tokens in this minute. Twenty requests arrive at the same moment.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"slices"
	"sync"

	"github.com/redis/go-redis/v9"
)

const (
	limit  = 30_000
	prompt = 2_000 // a prompt has 2,000 tokens
	most   = 1_000 // an answer has 1,000 at most
)

// what the model will really write, nobody knows it yet
var answers = []int{170, 205, 102, 419, 252, 295, 129, 96, 84, 60, 255, 331, 198, 441, 80, 163, 316, 324, 234, 191}

var reserve = redis.NewScript(`
//@ Look and lend in one step. Nobody can come between.
local left = tonumber(redis.call('GET', KEYS[1]))
local need = tonumber(ARGV[2])
if left < need then return 0 end
redis.call('DECRBY', KEYS[1], need)
//@ The open loan has the name of the request.
redis.call('HSET', KEYS[2], ARGV[1], need)                      -- an open loan, with the name of the request
return 1`)

var settle = redis.NewScript(`
local lent = redis.call('HGET', KEYS[2], ARGV[1])
//@ A second settlement finds no loan and changes nothing.
if not lent then return 0 end                                   -- settled before, so do nothing
redis.call('HDEL', KEYS[2], ARGV[1])
//@ What was lent and not used goes back.
redis.call('INCRBY', KEYS[1], tonumber(lent) - tonumber(ARGV[2]))
return 1`)

var (
	ctx  = context.Background()
	keys = []string{"left:team-tea", "open:team-tea"}
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

// together does the work of all twenty at the same moment.
func together(work func(n int)) {
	var crew sync.WaitGroup
	start := make(chan struct{})
	for n := range 20 {
		crew.Go(func() {
			<-start
			work(n)
		})
	}
	close(start)
	crew.Wait()
}

// thousands writes 30000 as 30,000.
func thousands(n int) string { return fmt.Sprintf("%d,%03d", n/1000, n%1000) }

func main() {
	options := must(redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0")))
	options.PoolSize = 20
	r := redis.NewClient(options)
	defer r.Close()

	must(r.Set(ctx, "used", 0, 0).Result())
	var looked sync.WaitGroup
	looked.Add(20)
	together(func(n int) { // look first, count when the answer is complete
		//@ The careless way: look now, count later.
		allowed := must(r.Get(ctx, "used").Int()) < limit
		looked.Done()
		looked.Wait() // all of them have looked, now the model works
		if allowed {
			must(r.IncrBy(ctx, "used", int64(prompt+answers[n])).Result())
		}
	})
	fmt.Println("look first, count later:  ", thousands(must(r.Get(ctx, "used").Int())), "tokens used of", thousands(limit))

	must(r.Set(ctx, keys[0], limit, 0).Result())
	var passed []int
	var lock sync.Mutex
	together(func(n int) {
		if must(reserve.Run(ctx, r, keys, n, prompt+most).Bool()) {
			lock.Lock()
			defer lock.Unlock()
			passed = append(passed, n)
		}
	})
	fmt.Println("reserve the largest case: ", len(passed), "requests pass,", 20-len(passed), "are told to wait, left:", must(r.Get(ctx, keys[0]).Result()))

	used := 0
	for i, n := range passed { // the first one that passed gets the first answer
		cost := prompt + answers[i]
		//@ Every answer is ready and is settled.
		must(settle.Run(ctx, r, keys, n, cost).Result())
		used += cost
	}
	must(settle.Run(ctx, r, keys, passed[0], prompt+answers[0]).Result()) // the message comes a second time
	left := must(r.Get(ctx, keys[0]).Int())
	fmt.Printf("after settling:            used %s, left %s, together %s\n", thousands(used), thousands(left), thousands(used+left))

	more := 0
	for n := range 20 {
		//@ The ten that were refused try again.
		if !slices.Contains(passed, n) && must(reserve.Run(ctx, r, keys, n, prompt+most).Bool()) {
			more++
		}
	}
	fmt.Println("now also pass:            ", more, "more, open loans:", must(r.HLen(ctx, keys[1]).Result()))
}
