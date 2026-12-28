//@note The forty workers are goroutines that share one go-redis client. Its pool gets forty connections, one for each worker. The buyers come through a channel, which hands every buyer to one worker only.
// A flash sale: 5,000 people, 100 phones, one real Redis. First the careless way, then one script that cannot be interrupted.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"slices"
	"strings"
	"sync"

	"github.com/redis/go-redis/v9"
)

const workers = 40

var (
	ctx = context.Background()
	r   *redis.Client
)

var take = redis.NewScript(`
//@ One phone for each person, also when somebody presses twice.
if redis.call('SISMEMBER', KEYS[2], ARGV[1]) == 1 then return 'already' end
//@ Look at the stock.
if tonumber(redis.call('GET', KEYS[1])) < 1 then return 'sold out' end
//@ Lower it. Nobody can have come between these two lines.
redis.call('DECR', KEYS[1])
redis.call('SADD', KEYS[2], ARGV[1])
//@ The order is safe in the stream before the buyer hears yes.
redis.call('XADD', KEYS[3], '*', 'buyer', ARGV[1])
return 'yes'
`)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// get stops the program if Redis reports an error, and gives back the answer otherwise.
func get[T any](answer T, err error) T {
	must(err)
	return answer
}

func careless(buyer string) string {
	//@ The careless way: two commands, and a gap between them.
	if get(r.Get(ctx, "stock").Int()) > 0 { // others look at the same moment
		must(r.Decr(ctx, "stock").Err())
		must(r.XAdd(ctx, &redis.XAddArgs{Stream: "orders", Values: []string{"buyer", buyer}}).Err())
		return "yes"
	}
	return "sold out"
}

func script(buyer string) string {
	return get(take.Run(ctx, r, []string{"stock", "buyers", "orders"}, buyer).Text())
}

// sale returns how often each answer was given.
func sale(way func(buyer string) string, buyers []string) map[string]int {
	must(r.FlushAll(ctx).Err())
	must(r.Set(ctx, "stock", 100, 0).Err())
	answers, line := map[string]int{}, make(chan string)
	var guard sync.Mutex
	var crowd sync.WaitGroup
	for range workers {
		crowd.Go(func() {
			for buyer := range line {
				answer := way(buyer)
				guard.Lock()
				answers[answer]++
				guard.Unlock()
			}
		})
	}
	for _, buyer := range buyers {
		line <- buyer
	}
	close(line)
	crowd.Wait()
	return answers
}

func main() {
	options := get(redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0")))
	options.PoolSize = workers
	r = redis.NewClient(options)
	defer r.Close()

	people := make([]string, 5000)
	for n := range people {
		people[n] = fmt.Sprint("p", n)
	}
	sale(careless, people)
	fmt.Println("careless: more than 100 phones sold?", get(r.XLen(ctx, "orders").Result()) > 100, "  stock below zero?", get(r.Get(ctx, "stock").Int()) < 0)

	answers := sale(script, slices.Concat(people, people[:300])) // 300 people press twice
	fmt.Println("script:   sold", get(r.XLen(ctx, "orders").Result()), "  stock", get(r.Get(ctx, "stock").Int()),
		"  answers: yes", answers["yes"], "and sold out", answers["sold out"], "  different buyers", get(r.SCard(ctx, "buyers").Result()))
	fmt.Println("asked again:", script(get(r.SRandMember(ctx, "buyers").Result())))

	first := get(r.XRangeN(ctx, "orders", "-", "+", 1).Result())[0]
	buyer, _ := first.Values["buyer"].(string)
	fmt.Println("the first order waits in the stream:", strings.HasPrefix(buyer, "p"), "and", get(r.XLen(ctx, "orders").Result()), "orders are ready for the workers")
}
