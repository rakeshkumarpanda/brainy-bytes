//@note The script runs inside Redis, so it is the same text in every language. The type redis.Script of go-redis tries the short fingerprint first and sends the whole script only when Redis does not know it yet.
// Who is online? Every device sends a sign of life each 10 seconds. Redis keeps the last one of each device.
package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"strings"

	"github.com/redis/go-redis/v9"
)

//@ The patience is two and a half pauses, so one lost sign does no harm.
const beat, grace = 10, 25 // a device may miss one beat and still counts as here

//@ The script looks for all devices with an old last sign in one step, because the set is sorted by the time.
//@ Then it counts the devices of the person. Only when the last one is gone, the person is gone.
var sweepScript = redis.NewScript(`
-- remove devices that were silent too long, and tell which people have no device left
local gone, dead = {}, redis.call('ZRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])
for _, device in ipairs(dead) do
  redis.call('ZREM', KEYS[1], device)
  local person = string.match(device, '^[^/]+')
  if redis.call('HINCRBY', KEYS[2], person, -1) == 0 then
    redis.call('HDEL', KEYS[2], person)
    gone[#gone + 1] = person
  end
end
return gone
`)

type Presence struct {
	ctx   context.Context
	redis *redis.Client
}

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func (p Presence) sign(device string, now int) {
	//@ ZADD answers 1 for a new entry and 0 for a renewed one, so we know whether this is a change.
	if must(p.redis.ZAdd(p.ctx, "seen", redis.Z{Score: float64(now), Member: device}).Result()) == 1 { // 1 when the device is new
		person, _, _ := strings.Cut(device, "/")
		if must(p.redis.HIncrBy(p.ctx, "devices", person, 1).Result()) == 1 {
			fmt.Printf("%4d s  %s comes online with %s\n", now, person, device)
		}
	}
}

func (p Presence) sweep(now int) {
	gone := must(sweepScript.Run(p.ctx, p.redis, []string{"seen", "devices"}, now-grace).StringSlice())
	for _, person := range gone {
		fmt.Printf("%4d s  %s goes offline\n", now, person)
	}
}

func main() {
	url := os.Getenv("SD_REDIS_URL")
	if url == "" {
		url = "redis://127.0.0.1:6379/0"
	}
	p := Presence{context.Background(), redis.NewClient(must(redis.ParseURL(url)))}
	defer p.redis.Close()
	// the seconds in which a device sends nothing: from the first number up to the second one
	silent := map[string][2]int{"ben/phone": {20, 35}, "asha/phone": {30, 999}, "asha/laptop": {60, 999}}
	for now := 0; now <= 120; now++ { // we play two minutes, second by second
		if now%beat == 0 {
			for _, device := range []string{"asha/phone", "asha/laptop", "ben/phone"} {
				if quiet := silent[device]; now < quiet[0] || now >= quiet[1] {
					p.sign(device, now)
				}
			}
		}
		if now%5 == 0 {
			p.sweep(now)
		}
		if now == 34 {
			last := must(p.redis.ZScore(p.ctx, "seen", "ben/phone").Result())
			fmt.Println("  34 s  Ben is in a tunnel, last sign", last, "s, still shown as online")
		}
	}
	fmt.Println("online at the end:", must(p.redis.HKeys(p.ctx, "devices").Result()))
}
