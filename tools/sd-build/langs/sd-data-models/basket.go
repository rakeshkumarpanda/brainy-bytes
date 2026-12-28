// @note The client is go-redis. Every command of Redis is a method with nearly the same name, for example HINCRBY is HIncrBy. A key that is gone gives the error redis.Nil.
// Three jobs for a key value store: a session that expires, a basket, and a list of best sellers. On a real Redis.
package main

import (
	"cmp"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/redis/go-redis/v9"
)

type session struct {
	User int    `json:"user"`
	Name string `json:"name"`
}

var ctx = context.Background()

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// read returns the text of a key, or "nil" when the key is not there.
func read(r *redis.Client, key string) string {
	text, err := r.Get(ctx, key).Result()
	if errors.Is(err, redis.Nil) {
		return "nil"
	}
	must(err)
	return text
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	r := redis.NewClient(options)
	defer r.Close()

	// 1. A session: one key, one value, and a time to live
	text, err := json.Marshal(session{7, "Asha"})
	must(err)
	//@ The last value is the time to live. After that Redis removes the key by itself.
	must(r.Set(ctx, "session:ab12", text, 300*time.Millisecond).Err())
	fmt.Println("session now:       ", read(r, "session:ab12"))
	//@ Wait until the time is over, then ask again.
	time.Sleep(400 * time.Millisecond)
	fmt.Println("after 0.4 seconds: ", read(r, "session:ab12"))

	// 2. A basket: a hash, so that one item can change without rewriting the others
	//@ A hash holds several fields under one key.
	must(r.HSet(ctx, "basket:7", "book:10", 1, "book:11", 2).Err())
	//@ Only this field changes, and Redis does it in one step, so two clicks cannot get in each other's way.
	must(r.HIncrBy(ctx, "basket:7", "book:10", 1).Err())
	basket, err := r.HGetAll(ctx, "basket:7").Result()
	must(err)
	fmt.Println("basket of user 7:  ", basket)

	// 3. Best sellers: a sorted set keeps its members in order of their score
	for _, sale := range []redis.Z{{Member: "Dune", Score: 41}, {Member: "Emma", Score: 17}, {Member: "The Hobbit", Score: 63}, {Member: "Dune", Score: 5}} {
		//@ Add to the score of a member. The set stays sorted all the time.
		must(r.ZIncrBy(ctx, "sold:2026-12", sale.Score, sale.Member.(string)).Err())
	}
	top, err := r.ZRevRangeWithScores(ctx, "sold:2026-12", 0, 1).Result()
	must(err)
	fmt.Print("top two:            ")
	for _, book := range top {
		fmt.Printf("(%v, %.1f) ", book.Member, book.Score)
	}
	fmt.Println()

	// 4. The question that this model cannot answer directly
	for u := 100; u < 1100; u++ {
		must(r.HSet(ctx, fmt.Sprintf("basket:%d", u), fmt.Sprintf("book:%d", u%40), 1).Err())
	}
	asked, found := 0, 0
	//@ Walk through all keys that begin with basket, in portions.
	keys := r.Scan(ctx, 0, "basket:*", 500).Iterator()
	for keys.Next(ctx) {
		asked++
		has, err := r.HExists(ctx, keys.Val(), "book:10").Result()
		must(err)
		if has {
			found++
		}
	}
	must(keys.Err())
	fmt.Printf("who has book 10 in the basket? looked into %d baskets to find %d\n", asked, found)
}
