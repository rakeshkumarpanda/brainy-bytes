//@note The method Pipelined of go-redis collects the commands of a function and sends them together. The pages are slices inside slices, and reflect.DeepEqual compares them completely.
//@varies The random numbers of Go are others than those of Python, so the number of writes differs a little. The mix saves 83 percent of them in place of 84, and the conclusions are the same.
// Three ways to build the same feed, on a real Redis: deliver everything, collect everything, or a mix.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"math"
	"math/rand/v2"
	"os"
	"reflect"
	"slices"
	"strconv"

	"github.com/redis/go-redis/v9"
)

const users, star, pageSize, keep = 2000, 0, 20, 800

type post struct{ n, author int }

var (
	ctx       = context.Background()
	r         *redis.Client
	random    = rand.New(rand.NewPCG(7, 7))
	follows   [users][]int // the people whom somebody follows
	followers [users][]int // the other direction
	posts     []post
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func anybody() int { return 1 + random.IntN(users-1) } // everybody except the star

// sample chooses n different people.
func sample(n int) []int {
	var chosen []int
	for len(chosen) < n {
		if one := anybody(); !slices.Contains(chosen, one) {
			chosen = append(chosen, one)
		}
	}
	return chosen
}

// thousands writes 47851 as 47,851.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

// write saves each post in the list of its author. Up to limit followers, it puts its number into their feeds too.
func write(way string, limit int) (done int) {
	_, err := r.Pipelined(ctx, func(pipe redis.Pipeliner) error {
		for _, p := range posts {
			entry := redis.Z{Score: float64(p.n), Member: p.n}
			pipe.ZAdd(ctx, fmt.Sprintf("%s:own:%d", way, p.author), entry)
			done++
			if len(followers[p.author]) > limit {
				continue
			}
			for _, f := range followers[p.author] {
				feed := fmt.Sprintf("%s:feed:%d", way, f)
				pipe.ZAdd(ctx, feed, entry)
				//@ Keep only the newest 800 entries of a feed.
				pipe.ZRemRangeByRank(ctx, feed, 0, -keep-1)
				done++
			}
		}
		return nil
	})
	must(err)
	return done
}

// read looks at the feed itself, and at the lists of all authors who are not delivered.
func read(way string, user, limit int) (page []int, looks int) {
	var keys []string
	if limit > 0 {
		keys = append(keys, fmt.Sprintf("%s:feed:%d", way, user))
	}
	for _, author := range follows[user] {
		//@ Whoever was not delivered must be collected.
		if len(followers[author]) > limit {
			keys = append(keys, fmt.Sprintf("%s:own:%d", way, author))
		}
	}
	for _, key := range keys {
		found, err := r.ZRangeArgs(ctx, redis.ZRangeArgs{Key: key, Start: 0, Stop: pageSize - 1, Rev: true}).Result()
		must(err)
		for _, text := range found {
			n, err := strconv.Atoi(text)
			must(err)
			page = append(page, n)
		}
	}
	slices.SortFunc(page, func(a, b int) int { return b - a })
	return page[:min(pageSize, len(page))], len(keys)
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	r = redis.NewClient(options)
	defer r.Close()

	total := 0
	for u := 1; u < users; u++ {
		//@ Everybody follows the star and 20 others.
		follows[u] = append(slices.DeleteFunc(sample(20), func(f int) bool { return f == u }), star)
		//@ The other direction, which we need for delivery.
		for _, author := range follows[u] {
			followers[author] = append(followers[author], u)
		}
		total += len(follows[u]) - 1 // without the star
	}
	byStar := 0
	for n := 1; n <= 400; n++ {
		author := anybody()
		if n%20 == 0 {
			author = star
			byStar++
		}
		posts = append(posts, post{n, author})
	}
	fmt.Printf("%s people, star has %s followers, the others %.0f on average\n", thousands(users), thousands(len(followers[star])), float64(total)/(users-1))
	fmt.Printf("%d posts, %d of them by star\n\n", len(posts), byStar)

	readers := sample(300)
	var pages [][][]int
	fmt.Println("way                       writes   lists looked at for one page")
	//@ A single number, the limit, turns one way into the other.
	for _, w := range []struct {
		name, way string
		limit     int
	}{{"deliver everything", "push", math.MaxInt}, {"collect everything", "pull", 0}, {"deliver up to 1,000", "mix", 1000}} {
		done := write(w.way, w.limit)
		var got [][]int
		looks := 0
		for _, user := range readers {
			page, n := read(w.way, user, w.limit)
			got = append(got, page)
			looks += n
		}
		pages = append(pages, got)
		fmt.Printf("%-22s %9s   %6.1f\n", w.name, thousands(done), float64(looks)/float64(len(readers)))
	}
	same := reflect.DeepEqual(pages[0], pages[1]) && reflect.DeepEqual(pages[1], pages[2])
	fmt.Println("\nall three give every reader the same page:", same)
}
