// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "unique" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/redis/go-redis/v9.
// Run it with go run unique.go.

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
			people[i] = fmt.Sprintf("user%d", random.IntN(150_000))
			truth[people[i]], different[people[i]] = true, true
		}
		byHour += len(different)
		for part := range slices.Chunk(people, 5_000) {
			must(r.PFAdd(ctx, key, part...).Result())
			must(r.SAdd(ctx, "exact", part...).Result())
		}
	}

	fmt.Println("views:                    ", 6*60_000)
	fmt.Println("different people, exact:  ", len(truth))
	fmt.Println("the six hours added up:   ", byHour)
	guess := must(r.PFCount(ctx, hours...).Result())
	exact := float64(len(truth))
	fmt.Printf("six sketches put together: %d   error %.1f%%\n", guess, math.Abs(float64(guess)-exact)/exact*100)
	sketch, list := must(r.MemoryUsage(ctx, "seen:0").Result()), must(r.MemoryUsage(ctx, "exact", 0).Result())
	fmt.Println("one sketch needs", sketch/1000, "KB, the full list", list/1000, "KB")
}
