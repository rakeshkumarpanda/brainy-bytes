//@note Redis runs the script, not Go, so the script is the same text in every language. The type redis.Script sends it only once and after that only its short hash.
// The stale set. A slow reader puts an old price into the cache after the writer has deleted it.
// We play the unlucky order step by step on a real Redis, first without and then with a lease.
package main

import (
	"cmp"
	"context"
	"crypto/rand"
	"errors"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/redis/go-redis/v9"
)

// Store the value only if the token from our own miss is still there. Redis runs a script without interruption.
//@ A small script that runs inside Redis. Nothing else can happen between its lines.
var setWithLease = redis.NewScript(`
//@ Compare my token with the one that is stored.
if redis.call('GET', KEYS[2]) == ARGV[1] then
  redis.call('SET', KEYS[1], ARGV[2], 'EX', 60)
  redis.call('DEL', KEYS[2])
  return 1
end
return 0
`)

var databasePrice = 450

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// cached returns the text in the cache, or "nil" when the key is not there.
func cached(ctx context.Context, r *redis.Client) string {
	text, err := r.Get(ctx, "price").Result()
	if errors.Is(err, redis.Nil) {
		return "nil"
	}
	must(err)
	return text
}

func play(ctx context.Context, r *redis.Client, withLease bool) {
	keys := []string{"price", "price:lease"}
	must(r.Del(ctx, keys...).Err())
	databasePrice = 450
	token := rand.Text()
	fmt.Println("reader: looks in the cache and finds", cached(ctx, r))
	if withLease {
		//@ The miss gives the reader a token. NX means: only if nobody else has one. It dies after 10 seconds.
		must(r.SetNX(ctx, "price:lease", token, 10*time.Second).Err())
	}
	//@ The reader has the old price in its hand now.
	seen := databasePrice
	fmt.Println("reader: reads", seen, "from the database and is then held up")
	databasePrice = 500
	//@ The writer deletes the copy and also the token.
	must(r.Del(ctx, keys...).Err())
	fmt.Println("writer: sets the price to 500 and deletes the copy")
	if withLease {
		//@ The reader tries to store what it has seen.
		stored, err := setWithLease.Run(ctx, r, keys, token, seen).Bool()
		must(err)
		answer := "refused, the token is gone"
		if stored {
			answer = "stored"
		}
		fmt.Println("reader: wants to store", seen, "->", answer)
	} else {
		must(r.Set(ctx, "price", seen, 60*time.Second).Err())
		fmt.Println("reader: stores", seen)
	}
	fmt.Println("result: cache", cached(ctx, r), "database", databasePrice)
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	r := redis.NewClient(options)
	defer r.Close()
	ctx := context.Background()
	fmt.Println("without a lease")
	play(ctx, r, false)
	fmt.Println("with a lease")
	play(ctx, r, true)
}
