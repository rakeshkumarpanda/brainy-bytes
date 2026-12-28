//@note The type redis.Script calls a script by its fingerprint and loads it when Redis does not know it yet. The answer is a slice of any, and here it holds a number and a text.
// Two limits for each customer: requests in a second, and expensive jobs at the same time. The plan decides the numbers.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"strconv"
	"strings"

	"github.com/redis/go-redis/v9"
)

type Plan struct{ rate, burst, jobs int }

var (
	ctx     = context.Background()
	r       *redis.Client
	//@ The burst lets somebody be quick for a moment, as when a page loads ten things.
	plans   = map[string]Plan{"free": {2, 4, 1}, "team": {20, 40, 3}}
	tenants = map[string]string{"small": "free", "whale": "team"}
)

var bucket = redis.NewScript(`
local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
local rate, burst, now = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
local tokens = math.min(burst, (tonumber(b[1]) or burst) + (now - (tonumber(b[2]) or now)) * rate)
local ok = tokens >= 1
if ok then tokens = tokens - 1 end
redis.call('HSET', KEYS[1], 'tokens', tostring(tokens), 'at', tostring(now))
redis.call('EXPIRE', KEYS[1], math.ceil(burst / rate) + 1)
if ok then return {1, '0'} end
return {0, tostring((1 - tokens) / rate)}
`)

var slot = redis.NewScript(`
//@ Each running job has an end written beside it. If the worker dies, its place becomes free after that.
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])         -- slots of workers that died
//@ Count and take a place in one step, so that two servers cannot take the last place together.
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) then return 0 end
redis.call('ZADD', KEYS[1], ARGV[3], ARGV[4])
return 1
`)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func request(tenant string, now int) string {
	p := plans[tenants[tenant]]
	answer := must(bucket.Run(ctx, r, []string{"rate:" + tenant}, p.rate, p.burst, now).Slice())
	if answer[0] == int64(1) {
		return "200"
	}
	wait := must(strconv.ParseFloat(answer[1].(string), 64))
	//@ Tell the client how long to wait, in the header Retry-After.
	return fmt.Sprintf("429 try again in %.1f s", wait)
}

func begin(tenant, job string, now int) string {
	const lease = 300
	ok := must(slot.Run(ctx, r, []string{"jobs:" + tenant}, now, plans[tenants[tenant]].jobs, now+lease, job).Int())
	if ok == 1 {
		return "started"
	}
	return "waits"
}

func requests(tenant string, now, count int) []string {
	var answers []string
	for range count {
		answers = append(answers, request(tenant, now))
	}
	return answers
}

func list(answers []string) string { return "[" + strings.Join(answers, ", ") + "]" }

func main() {
	r = redis.NewClient(must(redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))))
	defer r.Close()

	answers, served := requests("whale", 100, 60), 0
	for _, answer := range answers {
		if answer == "200" {
			served++
		}
	}
	fmt.Println("whale sends 60 requests at once:", served, "served, the next answer:", answers[59])
	fmt.Println("small, in the same moment:      ", list(requests("small", 100, 5)))
	fmt.Println("small, one second later:        ", list(requests("small", 101, 3)))

	var exports []string
	for i := range 4 {
		exports = append(exports, begin("whale", fmt.Sprintf("export-%d", i), 100))
	}
	fmt.Println("whale starts four exports:      ", list(exports))
	fmt.Println("small starts one:               ", begin("small", "export-1", 100))
	must(r.ZRem(ctx, "jobs:whale", "export-0").Result())
	fmt.Println("one of the whale is finished:   ", begin("whale", "export-3", 160))
	fmt.Println("a worker died without a word:   ", begin("small", "export-2", 200), "| after its lease:", begin("small", "export-2", 401))
}
