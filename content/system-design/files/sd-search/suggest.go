// 2.7 Search and typeahead
// Program "suggest" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/redis/go-redis/v9.
// Run it with go run suggest.go.

// Suggestions from a real Redis, in two ways: one sorted list of all words, and a small ranking for each prefix.
package main

import (
	"context"
	"fmt"
	"log"
	"os"

	"github.com/redis/go-redis/v9"
)

const top = 5

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func searched(ctx context.Context, r *redis.Client, word string, times float64) {
	for end := 1; end <= len(word); end++ {
		key := "top:" + word[:end]
		must(r.ZIncrBy(ctx, key, times, word).Result())
		must(r.ZRemRangeByRank(ctx, key, 0, -top-1).Result())
	}
}

func main() {
	url := os.Getenv("SD_REDIS_URL")
	if url == "" {
		url = "redis://127.0.0.1:6379/0"
	}
	r := redis.NewClient(must(redis.ParseURL(url)))
	defer r.Close()
	ctx := context.Background()
	searches := []redis.Z{
		{Member: "team", Score: 95}, {Member: "tea", Score: 90}, {Member: "teacher", Score: 80}, {Member: "toy", Score: 70},
		{Member: "teapot", Score: 60}, {Member: "ten", Score: 40}, {Member: "table", Score: 85}, {Member: "teal", Score: 5},
	}

	for _, s := range searches {
		must(r.ZAdd(ctx, "words", redis.Z{Member: s.Member, Score: 0}).Result()) // equal scores, so sorted by name
	}
	begins := redis.ZRangeArgs{Key: "words", ByLex: true, Start: "[tea", Stop: "[tea\xff"}
	fmt.Println("by name  tea:", must(r.ZRangeArgs(ctx, begins).Result()))

	for _, s := range searches {
		word := s.Member.(string)
		for end := 1; end <= len(word); end++ {
			key := "top:" + word[:end]
			must(r.ZAdd(ctx, key, s).Result())
			must(r.ZRemRangeByRank(ctx, key, 0, -top-1).Result()) // keep only the best five
		}
	}
	fmt.Println("by count te :", must(r.ZRangeArgs(ctx, redis.ZRangeArgs{Key: "top:te", Start: 0, Stop: 2, Rev: true}).Result()))
	fmt.Println("by count tea:", must(r.ZRangeArgs(ctx, redis.ZRangeArgs{Key: "top:tea", Start: 0, Stop: 2, Rev: true}).Result()))

	searched(ctx, r, "teapot", 100) // a teapot is in the news today
	fmt.Print("a day later :")
	for _, z := range must(r.ZRevRangeWithScores(ctx, "top:te", 0, 2).Result()) {
		fmt.Printf(" (%v, %v)", z.Member, z.Score)
	}
	fmt.Println()
	fmt.Println("in top:t     :", must(r.ZScore(ctx, "top:t", "teapot").Result()))
	fmt.Println("keys for prefixes:", len(must(r.Keys(ctx, "top:*").Result())))
}
