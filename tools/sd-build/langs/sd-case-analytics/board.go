//@note go-redis takes the players as structs of the type redis.Z with a score and a member. A score is a float64, exact up to 2 to the power of 53. An int64 holds the points with the time behind them.
//@varies The random points of Go are others than those of Python, so the players, points and places differ. The place from Redis and the place counted by hand are equal here too.
// A leaderboard for 200,000 players on a real Redis: the top, my place, my neighbours, and what happens with equal points.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"math/rand/v2"
	"os"
	"slices"
	"strings"

	"github.com/redis/go-redis/v9"
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

// thousands writes 10000 as 10,000.
func thousands(n int64) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func show(players []redis.Z) string {
	var parts []string
	for _, p := range players {
		parts = append(parts, fmt.Sprintf("(%s, %.0f)", p.Member, p.Score))
	}
	return "[" + strings.Join(parts, ", ") + "]"
}

// places asks for a part of a sorted set, from the highest score down.
func places(key string, from, to int64) redis.ZRangeArgs {
	return redis.ZRangeArgs{Key: key, Start: from, Stop: to, Rev: true}
}

func main() {
	ctx := context.Background()
	r := redis.NewClient(must(redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))))
	defer r.Close()
	random := rand.New(rand.NewPCG(11, 11))
	players := make([]redis.Z, 200_000)
	for n := range players {
		players[n] = redis.Z{Member: fmt.Sprintf("p%06d", n), Score: float64(random.IntN(1_000_000))}
	}
	for part := range slices.Chunk(players, 10_000) {
		//@ Add players with their points, in parcels.
		must(r.ZAdd(ctx, "board", part...).Result())
	}

	//@ The top three, from the highest down.
	fmt.Println("top three:", show(must(r.ZRangeArgsWithScores(ctx, places("board", 0, 2)).Result())))
	me, mine := "p123456", players[123_456].Score
	//@ The place, counted from 0.
	place := must(r.ZRevRank(ctx, "board", me).Result())
	fmt.Printf("%s has %s points and place %s\n", me, thousands(int64(mine)), thousands(place+1))
	better := 0
	for _, p := range players {
		//@ The same place, found by looking at everybody.
		if p.Score > mine || p.Score == mine && p.Member.(string) > me {
			better++
		}
	}
	fmt.Println("counted by hand:", 1+better)
	//@ One before me and one after me.
	fmt.Println("around me:", show(must(r.ZRangeArgsWithScores(ctx, places("board", place-1, place+1)).Result())))
	must(r.ZIncrBy(ctx, "board", 5_000, me).Result())
	fmt.Println("after 5,000 more points: place", thousands(must(r.ZRevRank(ctx, "board", me).Result())+1))

	// Equal points: Redis orders by the name. Fair is who was there first, so we hide the time in the score.
	const end, factor = 2_000_000_000, 1 << 31 // end: some second far in the future
	for _, win := range []struct {
		name           string
		points, second int64
	}{{"adam", 500, 1_800_000_000}, {"zoe", 500, 1_800_000_060}} {
		must(r.ZAdd(ctx, "plain", redis.Z{Member: win.name, Score: float64(win.points)}).Result())
		//@ The points in front, the time behind.
		score := win.points*factor + (end - win.second) // earlier means a larger rest
		must(r.ZAdd(ctx, "fair", redis.Z{Member: win.name, Score: float64(score)}).Result())
	}
	plain, fair := must(r.ZRangeArgs(ctx, places("plain", 0, -1)).Result()), must(r.ZRangeArgs(ctx, places("fair", 0, -1)).Result())
	fmt.Printf("equal points, plain: [%s]   with the time: [%s]\n", strings.Join(plain, ", "), strings.Join(fair, ", "))
	score := must(r.ZScore(ctx, "fair", "adam").Result())
	fmt.Printf("points of adam: %d   exact up to %s points\n", int64(score)/factor, thousands(1<<53/factor))
}
