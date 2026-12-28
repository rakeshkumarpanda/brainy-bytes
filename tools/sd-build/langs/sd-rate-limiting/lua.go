//@note Redis runs the script, not Go, so the script is the same text in every language. The type redis.Script of go-redis tries the short fingerprint first and sends the whole script only when Redis does not know it yet. Go has no default values for arguments, so the size of 20 stands at the calls of Ask.
// A token bucket that all app servers share. The whole decision runs inside Redis.
package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"slices"
	"sync"
	"sync/atomic"
	"time"

	"github.com/redis/go-redis/v9"
)

//@ The client sends the script once and then only its short fingerprint.
var take = redis.NewScript(`
//@ ARGV holds the values. They arrive as text, so they are turned into numbers.
local size, rate = tonumber(ARGV[1]), tonumber(ARGV[2])
//@ The time comes from Redis, so the clocks of the app servers do not matter.
local t = redis.call('TIME')
local now = t[1] * 1000 + math.floor(t[2] / 1000)
//@ The two stored numbers: the tokens and the time of the last look.
local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
//@ A new customer has no key yet and starts with a full bucket.
local tokens = tonumber(b[1]) or size
local at = tonumber(b[2]) or now
//@ The lazy refill from the last lesson.
tokens = math.min(size, tokens + (now - at) * rate / 1000)
local wait = 0
if tokens >= 1 then
  tokens = tokens - 1
else
  //@ How long until one whole token is there.
  wait = math.ceil((1 - tokens) * 1000 / rate)
end
redis.call('HSET', KEYS[1], 'tokens', tokens, 'at', now)
//@ After this time the bucket would be full anyway, so the key may go.
redis.call('PEXPIRE', KEYS[1], math.ceil(size * 1000 / rate))
return {wait == 0 and 1 or 0, math.floor(tokens), wait}
`)

type AppServer struct{ redis *redis.Client }

type Answer struct {
	OK     bool
	Left   int64
	WaitMs int64
}

func (s AppServer) Ask(ctx context.Context, customer string, size, rate int) Answer {
	//@ The name of the customer in braces, for a Redis cluster.
	key := "limit:{" + customer + "}"
	numbers, err := take.Run(ctx, s.redis, []string{key}, size, rate).Int64Slice()
	if err != nil {
		log.Fatal(err)
	}
	return Answer{OK: numbers[0] == 1, Left: numbers[1], WaitMs: numbers[2]}
}

// rush sends n requests of one customer, spread over the servers, all at once.
func rush(ctx context.Context, servers []AppServer, n int) int32 {
	var team sync.WaitGroup
	var allowed atomic.Int32
	for i := range n {
		team.Go(func() {
			if servers[i%len(servers)].Ask(ctx, "asha", 20, 10).OK {
				allowed.Add(1)
			}
		})
	}
	team.Wait()
	return allowed.Load()
}

func main() {
	url := os.Getenv("SD_REDIS_URL")
	if url == "" {
		url = "redis://127.0.0.1:6379/0"
	}
	options, err := redis.ParseURL(url)
	if err != nil {
		log.Fatal(err)
	}
	ctx := context.Background()
	var servers []AppServer
	for range 3 {
		client := redis.NewClient(options)
		defer client.Close()
		servers = append(servers, AppServer{client})
	}

	fmt.Println("a rush of 60 requests: allowed", rush(ctx, servers, 60))
	if servers[0].Ask(ctx, "asha", 20, 10).OK {
		fmt.Println("one more: allowed")
	} else {
		fmt.Println("one more: refused with a waiting time")
	}
	fmt.Println("another customer: allowed, tokens left", servers[1].Ask(ctx, "ben", 20, 10).Left)
	time.Sleep(1020 * time.Millisecond)
	fmt.Println("a second later, 60 again: allowed", rush(ctx, servers, 60))
	keys, err := servers[0].redis.Keys(ctx, "*").Result()
	if err != nil {
		log.Fatal(err)
	}
	slices.Sort(keys)
	fmt.Println("keys in Redis:", keys, " life of the key at most", 1000*20/10, "ms")
	start := time.Now()
	for i := range 2000 {
		servers[0].Ask(ctx, fmt.Sprintf("user%d", i%100), 1000, 1000)
	}
	fmt.Println("one decision takes less than a millisecond:", time.Since(start)/2000 < time.Millisecond)
}
