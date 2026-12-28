// 2.6 Rate limiting and load shedding
// Program "race" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/redis/go-redis/v9.
// Run it with go run race.go.

// 20 requests of one customer arrive on many app servers in the same moment. The limit is 10.
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"sync"
	"sync/atomic"
	"time"

	"github.com/redis/go-redis/v9"
)

const limit, crowdSize = 10, 20

type rule func(ctx context.Context, r *redis.Client, key string, together *sync.WaitGroup) (bool, error)

func lookThenWrite(ctx context.Context, r *redis.Client, key string, together *sync.WaitGroup) (bool, error) {
	count, err := r.Get(ctx, key).Int()
	together.Done()
	together.Wait() // the unlucky moment: everybody has looked, nobody has written
	if err != nil && !errors.Is(err, redis.Nil) {
		return false, err
	}
	if count >= limit {
		return false, nil
	}
	return true, r.Set(ctx, key, count+1, time.Minute).Err()
}

func oneStep(ctx context.Context, r *redis.Client, key string, together *sync.WaitGroup) (bool, error) {
	count, err := r.Incr(ctx, key).Result() // Redis adds and answers in one step
	together.Done()
	together.Wait()
	if err == nil && count == 1 {
		err = r.Expire(ctx, key, time.Minute).Err()
	}
	return count <= limit, err
}

func crowd(ctx context.Context, r *redis.Client, name string, decide rule) {
	var team, together sync.WaitGroup
	var allowed atomic.Int32
	together.Add(crowdSize)
	for range crowdSize {
		team.Go(func() {
			ok, err := decide(ctx, r, name, &together)
			if err != nil {
				log.Fatal(err)
			}
			if ok {
				allowed.Add(1)
			}
		})
	}
	team.Wait()
	fmt.Printf("%-16s allowed %2d of %d, the counter in Redis says %s\n", name, allowed.Load(), crowdSize, r.Get(ctx, name).Val())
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
	r := redis.NewClient(options)
	defer r.Close()
	ctx := context.Background()
	crowd(ctx, r, "look then write", lookThenWrite)
	crowd(ctx, r, "one step", oneStep)
}
