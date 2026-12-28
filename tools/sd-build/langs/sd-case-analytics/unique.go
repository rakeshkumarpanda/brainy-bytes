//@note The full list lies in Redis only to compare the sizes. The exact number is counted in the program with a map whose values say only true. The client takes the names as a slice of any.
//@varies The random people of Go are others than those of Python, so the numbers differ a little. The usual error of the sketch is below one percent, and in a single run it may be larger or smaller.
// How many different people saw the ad. The same people come back in other hours, so hours cannot simply be added.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"math"
	"math/rand/v2"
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

func main() {
	ctx := context.Background()
	r := redis.NewClient(must(redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))))
	defer r.Close()
	random := rand.New(rand.NewPCG(3, 3))
	truth, byHour := map[any]bool{}, 0
	var hours []string
	for hour := range 6 {
		key := fmt.Sprintf("seen:%d", hour)
		hours = append(hours, key)
		people, different := make([]any, 60_000), map[any]bool{} // 60,000 views in each hour
		for i := range people {
			//@ The same 150,000 people come again and again.
			people[i] = fmt.Sprintf("user%d", random.IntN(150_000))
			truth[people[i]], different[people[i]] = true, true
		}
		byHour += len(different)
		for part := range slices.Chunk(people, 5_000) {
			//@ The sketch of this hour.
			must(r.PFAdd(ctx, key, part...).Result())
			//@ The full list, only to check.
			must(r.SAdd(ctx, "exact", part...).Result())
		}
	}

	fmt.Println("views:                    ", 6*60_000)
	fmt.Println("different people, exact:  ", len(truth))
	fmt.Println("the six hours added up:   ", byHour)
	//@ Six sketches are joined, and people who came in several hours count once.
	guess := must(r.PFCount(ctx, hours...).Result())
	exact := float64(len(truth))
	fmt.Printf("six sketches put together: %d   error %.1f%%\n", guess, math.Abs(float64(guess)-exact)/exact*100)
	sketch, list := must(r.MemoryUsage(ctx, "seen:0").Result()), must(r.MemoryUsage(ctx, "exact", 0).Result())
	fmt.Println("one sketch needs", sketch/1000, "KB, the full list", list/1000, "KB")
}
