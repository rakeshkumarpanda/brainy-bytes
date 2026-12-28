//@note The client is go-redis. PFAdd and SAdd take values of any type, so the names stand in a slice of any.
package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"slices"

	"github.com/redis/go-redis/v9"
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

// visitors gives 40,000 names for each day, and half of them come back the next day.
func visitors(day int) []any {
	var names []any
	for i := day * 20_000; i < day*20_000+40_000; i++ {
		names = append(names, fmt.Sprintf("user:%d", i))
	}
	return names
}

func main() {
	ctx := context.Background()
	url := os.Getenv("SD_REDIS_URL")
	if url == "" {
		url = "redis://127.0.0.1:6379/0"
	}
	r := redis.NewClient(must(redis.ParseURL(url)))
	defer r.Close()

	var week, sets []string
	for day := range 7 {
		sketch, exact := fmt.Sprintf("day:%d", day), fmt.Sprintf("exact:%d", day)
		week, sets = append(week, sketch), append(sets, exact)
		for some := range slices.Chunk(visitors(day), 1000) {
			//@ PFADD adds names to the sketch. It returns 1 if a register has changed.
			must(r.PFAdd(ctx, sketch, some...).Result())
			//@ For comparison an exact set.
			must(r.SAdd(ctx, exact, some...).Result())
		}
	}

	exact := must(r.SCard(ctx, "exact:0").Result())
	fmt.Println("monday exactly", exact, " by the sketch", must(r.PFCount(ctx, "day:0").Result()))
	large := must(r.MemoryUsage(ctx, "exact:0", 0).Result()) > 1_000_000
	fmt.Println("bytes of the set above 1 million:", large, " bytes of the sketch", must(r.StrLen(ctx, "day:0").Result()))

	truth := len(must(r.SUnion(ctx, sets...).Result()))
	sum := int64(0)
	for _, day := range week {
		//@ The wrong way: people who come on two days are counted twice.
		sum += must(r.PFCount(ctx, day).Result())
	}
	fmt.Println("sum of the seven days", sum, " which counts people twice")
	//@ With several keys Redis merges them for the answer.
	fmt.Println("the week exactly", truth, " by the sketches", must(r.PFCount(ctx, week...).Result()))
	//@ And this keeps the merged sketch.
	must(r.PFMerge(ctx, "week", week...).Result())
	fmt.Println("one merged sketch for the week:", must(r.PFCount(ctx, "week").Result()), "in", must(r.StrLen(ctx, "week").Result()), "bytes")
	fmt.Println("does adding an old visitor change anything:", must(r.PFAdd(ctx, "day:0", "user:1").Result()) == 1)
}
