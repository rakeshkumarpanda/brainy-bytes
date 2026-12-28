//@note Every reader is a goroutine, and a WaitGroup waits for all of them. The counter is an atomic.Int32, because many goroutines add to it at once.
//@varies The functions have names in the style of Go. All numbers are the same.
// One popular page expires, and 50 readers want it in the same moment. Building the page takes 0.2 s.
package main

import (
	"cmp"
	"context"
	"crypto/rand"
	"errors"
	"fmt"
	"log"
	"os"
	"strconv"
	"sync"
	"sync/atomic"
	"time"

	"github.com/redis/go-redis/v9"
)

var (
	ctx    = context.Background()
	r      *redis.Client
	built  atomic.Int32
	//@ Delete the lock only if it still holds my own token.
	unlock = redis.NewScript("if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end return 0")
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func buildPage() string {
	built.Add(1)
	//@ Stands for the slow query.
	time.Sleep(200 * time.Millisecond)
	return "front page"
}

// lookup returns the page in the cache and says whether it was there.
func lookup() (string, bool) {
	page, err := r.Get(ctx, "page").Result()
	if errors.Is(err, redis.Nil) {
		return "", false
	}
	must(err)
	return page, true
}

func naive() string {
	page, ok := lookup()
	if !ok {
		//@ Without protection every reader who misses comes here.
		page = buildPage()
		must(r.Set(ctx, "page", page, time.Minute).Err())
	}
	return page
}

func oneBuilder() string {
	for range 100 {
		if page, ok := lookup(); ok {
			return page
		}
		token := rand.Text()
		//@ The lock. NX lets only one succeed, and after 5 seconds it disappears if the builder dies.
		mine, err := r.SetNX(ctx, "page:lock", token, 5*time.Second).Result()
		must(err)
		if mine {
			page := buildPage()
			must(r.Set(ctx, "page", page, time.Minute).Err())
			must(unlock.Run(ctx, r, []string{"page:lock"}, token).Err()) // give back only our own lock
			return page
		}
		//@ Everybody else sleeps for 20 ms and looks again.
		time.Sleep(20 * time.Millisecond)
	}
	return "no page after 100 tries"
}

func staleIsFine() string {
	page, err := r.HGetAll(ctx, "page2").Result()
	must(err)
	freshUntil, err := strconv.ParseInt(page["fresh_until"], 10, 64)
	must(err)
	//@ The soft limit is stored next to the text.
	if freshUntil > time.Now().UnixMilli() {
		return page["text"]
	}
	mine, err := r.SetNX(ctx, "page2:lock", 1, 5*time.Second).Result() // one reader renews it
	must(err)
	if mine {
		storePage2(buildPage(), time.Minute)
	}
	//@ No waiting: the old page is good enough for these readers.
	return page["text"]
}

func storePage2(text string, fresh time.Duration) {
	must(r.HSet(ctx, "page2", "text", text, "fresh_until", time.Now().Add(fresh).UnixMilli()).Err())
}

func crowd(name string, reader func() string) {
	built.Store(0)
	var quick atomic.Int32
	var people sync.WaitGroup
	for range 50 {
		people.Go(func() {
			start := time.Now()
			if page := reader(); page != "front page" {
				log.Fatal("wrong page: ", page)
			}
			if time.Since(start) < 150*time.Millisecond {
				quick.Add(1)
			}
		})
	}
	people.Wait()
	fmt.Printf("%-14s page built %2d times, readers served at once: %d\n", name, built.Load(), quick.Load())
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	r = redis.NewClient(options)
	defer r.Close()
	must(r.Ping(ctx).Err())

	crowd("naive", naive)
	must(r.Del(ctx, "page").Err())
	crowd("oneBuilder", oneBuilder)
	storePage2("front page", -time.Second) // it has just expired
	crowd("staleIsFine", staleIsFine)
}
