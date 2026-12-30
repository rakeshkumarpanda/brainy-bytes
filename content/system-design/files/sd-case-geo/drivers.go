// 8.5 Design nearby search and ride hailing
// Program "drivers" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/redis/go-redis/v9.
// Run it with go run drivers.go.

// Moving drivers in a real Redis: write a position, find the nearest, and get rid of ghosts.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"math"
	"math/rand/v2"
	"os"
	"strings"
	"time"

	"github.com/redis/go-redis/v9"
)

const now = 1_800_000_000 // we play with our own clock, in seconds

var (
	ctx = context.Background()
	r   *redis.Client
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func report(driver string, lon, lat float64, at int) {
	_, err := r.TxPipelined(ctx, func(pipe redis.Pipeliner) error {
		pipe.GeoAdd(ctx, "pos:blr", &redis.GeoLocation{Name: driver, Longitude: lon, Latitude: lat}) // where the driver is, the old place is overwritten
		pipe.ZAdd(ctx, "seen:blr", redis.Z{Score: float64(at), Member: driver})                      // when we heard of the driver last
		return nil
	})
	must(err)
}

func nearest(n int) string {
	near := redis.GeoSearchQuery{Longitude: 77.6050, Latitude: 12.9712, Radius: 2, RadiusUnit: "km", Sort: "ASC", Count: n}
	found, err := r.GeoSearchLocation(ctx, "pos:blr", &redis.GeoSearchLocationQuery{GeoSearchQuery: near, WithDist: true}).Result()
	must(err)
	var lines []string
	for _, d := range found {
		lines = append(lines, fmt.Sprintf("%s %.0f m", d.Name, d.Dist*1000))
	}
	return "[" + strings.Join(lines, ", ") + "]"
}

func sweep(now, silence int) int {
	quiet, err := r.ZRangeArgs(ctx, redis.ZRangeArgs{Key: "seen:blr", Start: "-inf", Stop: now - silence, ByScore: true}).Result()
	must(err)
	if len(quiet) > 0 {
		must(r.ZRem(ctx, "pos:blr", quiet).Err())
		must(r.ZRem(ctx, "seen:blr", quiet).Err())
	}
	return len(quiet)
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	r = redis.NewClient(options)
	defer r.Close()
	random := rand.New(rand.NewPCG(3, 3))

	for i := range 5000 {
		report(fmt.Sprintf("d%d", i), 77.45+0.30*random.Float64(), 12.85+0.25*random.Float64(), now-random.IntN(5))
	}
	report("ghost", 77.6051, 12.9712, now-600) // this phone fell silent ten minutes ago

	fmt.Println("drivers known:", r.ZCard(ctx, "pos:blr").Val())
	score, text := r.ZScore(ctx, "pos:blr", "ghost").Val(), r.GeoHash(ctx, "pos:blr", "ghost").Val()
	fmt.Printf("one position is one number: %.0f and as text %s\n", score, text[0])
	fmt.Println("before the sweep:", nearest(3))
	fmt.Println("swept away:", sweep(now, 30))
	fmt.Println("after the sweep: ", nearest(3))

	report("d42", 77.6052, 12.9713, now+4) // driver 42 moves next to us
	fmt.Println("d42 has moved:   ", nearest(1), "known:", r.ZCard(ctx, "pos:blr").Val())

	start := time.Now()
	for group := range 200 {
		_, err := r.Pipelined(ctx, func(pipe redis.Pipeliner) error {
			for i := range 500 {
				name := fmt.Sprintf("d%d", (group*500+i)%5000)
				pipe.GeoAdd(ctx, "pos:blr", &redis.GeoLocation{Name: name, Longitude: 77.45 + 0.30*random.Float64(), Latitude: 12.97})
			}
			return nil
		})
		must(err)
	}
	perSecond := 100_000 / time.Since(start).Seconds()
	fmt.Printf("positions written per second by one client, in groups of 500: about %d0,000\n", int(math.Round(perSecond/10_000)))
}
