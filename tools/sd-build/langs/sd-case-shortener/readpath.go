//@note CopyFrom of pgx sends the links with COPY. The function sort.SearchFloat64s finds the link that belongs to a random number, which is the work of random.choices with weights in Python.
//@varies The random numbers of Go are others than those of Python, so the counts differ a little and the conclusions are the same.
// The read path on a real Postgres and a real Redis: how many questions reach the database?
package main

import (
	"cmp"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"errors"
	"fmt"
	"log"
	"math/rand/v2"
	"os"
	"slices"
	"sort"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/redis/go-redis/v9"
)

const letters = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

//@ Ten bits for each link, as in the chapter on counting and checking at scale.
const bits = 10 * 5000 // a Bloom filter: ten bits for each link, seven marks

var (
	ctx    = context.Background()
	random = rand.New(rand.NewPCG(4, 4))
	bloom  [bits/8 + 1]byte
	db     *pgx.Conn
	cache  *redis.Client
	asked  = 0
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func randomCode() string {
	code := make([]byte, 7)
	for i := range code {
		code[i] = letters[random.IntN(62)]
	}
	return string(code)
}

func places(code string) (all [7]uint32) {
	hash := sha256.Sum256([]byte(code))
	for i := range all {
		all[i] = binary.BigEndian.Uint32(hash[i*4:]) % bits
	}
	return all
}

func mayExist(code string) bool {
	for _, p := range places(code) {
		if bloom[p/8]>>(p%8)&1 == 0 {
			return false
		}
	}
	return true
}

// find asks the database. An empty target means that there is no such link.
func find(code string) (target string) {
	asked++
	err := db.QueryRow(ctx, "SELECT target FROM link WHERE code = $1", code).Scan(&target)
	if !errors.Is(err, pgx.ErrNoRows) {
		must(err)
	}
	return target
}

func resolve(code string, useBloom bool) string {
	if useBloom && !mayExist(code) {
		return "" // surely never given out
	}
	known, err := cache.Get(ctx, "l:"+code).Result()
	if err == nil {
		//@ We stored an empty text for a code that does not exist.
		return known // an empty text means: we know that it does not exist
	}
	if !errors.Is(err, redis.Nil) {
		log.Fatal(err)
	}
	target := find(code)
	//@ Real links stay for an hour, the answer no only for 30 seconds, because the code may be given out soon.
	keep := time.Hour
	if target == "" {
		keep = 30 * time.Second
	}
	must(cache.Set(ctx, "l:"+code, target, keep).Err())
	return target
}

// thousands writes 30000 as 30,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func play(name string, clicks []string, useBloom bool) {
	asked = 0
	for _, code := range clicks {
		resolve(code, useBloom)
	}
	fmt.Printf("%-44s %6s clicks, %5s questions to Postgres\n", name, thousands(len(clicks)), thousands(asked))
}

// popular chooses links by their place in the list.
func popular(codes []string, n int) []string {
	upTo := make([]float64, len(codes))
	sum := 0.0
	for i := range codes {
		//@ The link on place 1 is clicked twice as often as place 2 and ten times as often as place 10.
		sum += 1 / float64(i+1)
		upTo[i] = sum
	}
	chosen := make([]string, n)
	for i := range chosen {
		chosen[i] = codes[sort.SearchFloat64s(upTo, random.Float64()*sum)]
	}
	return chosen
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	defer db.Close(ctx)
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	cache = redis.NewClient(options)
	defer cache.Close()

	codes := make([]string, 5000)
	for i := range codes {
		codes[i] = randomCode()
		for _, p := range places(codes[i]) {
			bloom[p/8] |= 1 << (p % 8)
		}
	}
	_, err = db.Exec(ctx, "CREATE TABLE link (code text PRIMARY KEY, target text NOT NULL)")
	must(err)
	_, err = db.CopyFrom(ctx, pgx.Identifier{"link"}, []string{"code", "target"}, pgx.CopyFromSlice(len(codes), func(i int) ([]any, error) {
		return []any{codes[i], "https://example.com/" + codes[i]}, nil
	}))
	must(err)

	people := popular(codes, 30_000)
	top := map[string]bool{}
	for _, code := range codes[:50] {
		top[code] = true
	}
	onTop := 0
	for _, code := range people {
		if top[code] {
			onTop++
		}
	}
	fmt.Printf("the 50 most popular of 5,000 links get %.0f%% of the clicks\n", 100*float64(onTop)/float64(len(people)))
	play("people, cache empty at the start", people, false)
	play("the same people again, cache warm", people, false)
	play("a robot repeats one code that does not exist", slices.Repeat([]string{"AAAAAAA"}, 3000), false)
	robot := make([]string, 3000)
	for i := range robot {
		robot[i] = randomCode()
	}
	play("a robot tries 3,000 different codes", robot, false)
	must(cache.FlushDB(ctx).Err())
	play("the same robot, with a Bloom filter in front", robot, true)
}
