// 2.2 Caching patterns and failures
// Program "policies" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/redis/go-redis/v9.
// Run it with go run policies.go.

// The same day of traffic against a real Redis with a memory limit, once for each eviction policy.
// 300 popular products are read all day. In between, a robot reads 6,000 other products once each.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"math"
	"math/rand/v2"
	"os"
	"strconv"
	"strings"
	"time"

	"github.com/redis/go-redis/v9"
)

var (
	ctx   = context.Background()
	r     *redis.Client
	value = strings.Repeat("x", 1000) // each product page is 1,000 bytes
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func set(name string, value int) {
	must(r.ConfigSet(ctx, name, strconv.Itoa(value)).Err())
}

func info(section, field string) int {
	n, err := strconv.Atoi(r.InfoMap(ctx, section).Item(section, field))
	must(err)
	return n
}

func read(key string) bool {
	err := r.Get(ctx, key).Err()
	if err == nil {
		return true
	}
	if !errors.Is(err, redis.Nil) {
		log.Fatal(err)
	}
	must(r.Set(ctx, key, value, time.Hour).Err())
	return false
}

func oneDay(policy string) (rate float64, keys, evicted int) {
	random := rand.New(rand.NewPCG(1, 1))
	must(r.FlushAll(ctx).Err())
	set("maxmemory", 0)
	must(r.ConfigSet(ctx, "maxmemory-policy", policy).Err())
	set("maxmemory", info("Memory", "used_memory")+700_000)
	for range 6000 {
		read(fmt.Sprintf("popular:%d", random.IntN(300)))
	}
	before := info("Stats", "evicted_keys")
	hits := 0
	for i := range 6000 {
		read(fmt.Sprintf("robot:%d", i))
		if read(fmt.Sprintf("popular:%d", random.IntN(300))) {
			hits++
		}
	}
	evicted = info("Stats", "evicted_keys") - before
	return float64(hits) / 6000, int(r.DBSize(ctx).Val()), evicted
}

func roundTo(n, step int) int {
	return int(math.Round(float64(n)/float64(step))) * step
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	r = redis.NewClient(options)
	defer r.Close()

	for _, policy := range []string{"allkeys-lru", "allkeys-lfu", "allkeys-random"} {
		rate, keys, evicted := oneDay(policy)
		fmt.Printf("%-15s hit rate of people %3.0f%%   keys in memory about %d, evicted about %d\n",
			policy, 100*rate, roundTo(keys, 100), roundTo(evicted, 1000))
	}

	must(r.ConfigSet(ctx, "maxmemory-policy", "allkeys-lfu").Err())
	set("maxmemory", 0)
	must(r.FlushAll(ctx).Err())
	must(r.Set(ctx, "quiet", "some text", 0).Err())
	must(r.Set(ctx, "busy", "some text", 0).Err())
	for range 1000 {
		must(r.Get(ctx, "busy").Err())
	}
	quiet, busy := r.ObjectFreq(ctx, "quiet").Val(), r.ObjectFreq(ctx, "busy").Val()
	fmt.Println("LFU counter after 0 reads:", quiet, "and after 1,000 reads: about", roundTo(int(busy), 10))

	must(r.ConfigSet(ctx, "maxmemory-policy", "noeviction").Err())
	set("maxmemory", info("Memory", "used_memory")+50_000)
	for i := range 1000 {
		err := r.Set(ctx, fmt.Sprintf("fill:%d", i), value, 0).Err()
		if redis.IsOOMError(err) {
			fmt.Println("noeviction:", err)
			break
		}
		must(err)
	}
	set("maxmemory", 0)
	must(r.FlushAll(ctx).Err())
}
