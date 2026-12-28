//@note The package golang.org/x/crypto/argon2 computes the raw hash, so a small struct keeps the salt beside it. The function count treats redis.Nil as zero, because this error only says that there is no such key.
// A login that does not talk too much. Unknown names cost the same time, and guesses are counted for each account and address.
package main

import (
	"cmp"
	"context"
	"crypto/rand"
	"crypto/subtle"
	"errors"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/redis/go-redis/v9"
	"golang.org/x/crypto/argon2"
)

type Stored struct{ salt, hash []byte }

func argon2id(password string, salt []byte) []byte {
	return argon2.IDKey([]byte(password), salt, 2, 19*1024, 1, 32)
}

func store(password string) Stored {
	salt := make([]byte, 16)
	rand.Read(salt) // this never fails
	return Stored{salt, argon2id(password, salt)}
}

func (s Stored) verify(password string) bool {
	return subtle.ConstantTimeCompare(s.hash, argon2id(password, s.salt)) == 1
}

var (
	ctx    = context.Background()
	r      *redis.Client
	users  = map[string]Stored{"asha": store("tea-and-rain-7")}
	//@ A hash for all names that do not exist. It costs as much as a real check.
	nobody = store("a password that belongs to nobody")
)

const same = "Name or password is wrong."

type Answer struct {
	status int
	words  string
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func count(key string) int {
	n, err := r.Get(ctx, key).Int()
	if !errors.Is(err, redis.Nil) {
		must(err)
	}
	return n
}

func failure(key string, clock time.Duration) {
	n, err := r.Incr(ctx, key).Result()
	must(err)
	if n == 1 {
		//@ The first failure starts a clock of 15 minutes. After that, the counter is gone.
		must(r.Expire(ctx, key, clock).Err()) // the count forgets itself
	}
}

func login(name, password, address string) Answer {
	pair, from := "fail:"+name+":"+address, "fail:from:"+address
	//@ Look at both counters before the expensive hash, so that guessing does not cost you computing time.
	if count(pair) >= 5 || count(from) >= 20 {
		return Answer{429, "Too many tries. Please wait a few minutes."}
	}
	stored, known := users[name]
	if !known {
		stored = nobody // unknown names are checked against nobody's password
	}
	//@ Even if somebody finds the password of nobody, nobody has no account.
	good := stored.verify(password) && known
	if !good {
		failure(pair, 15*time.Minute)
		failure(from, 15*time.Minute)
		return Answer{401, same}
	}
	must(r.Del(ctx, pair).Err())
	return Answer{200, "Welcome."}
}

func seconds(name string) float64 {
	start := time.Now()
	for i := range 5 {
		login(name, "wrong", fmt.Sprintf("test-%s-%d", name, i))
	}
	return time.Since(start).Seconds()
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	r = redis.NewClient(options)
	defer r.Close()

	show := func(what string, a Answer) { fmt.Println(what, a.status, a.words) }
	show("right password:   ", login("asha", "tea-and-rain-7", "203.0.113.5"))
	show("wrong password:   ", login("asha", "nope", "203.0.113.5"))
	show("unknown name:     ", login("zoe", "nope", "203.0.113.5"))
	ratio := seconds("asha") / seconds("zoe")
	fmt.Println("the times differ by less than half:", 0.5 < ratio && ratio < 2)

	var answers []int
	for i := range 7 {
		answers = append(answers, login("asha", fmt.Sprintf("guess %d", i), "198.51.100.9").status)
	}
	fmt.Println("seven guesses from one address:", answers)
	show("Asha herself, from her own home:", login("asha", "tea-and-rain-7", "203.0.113.5"))

	seen := map[int]int{}
	for i := range 22 {
		seen[login(fmt.Sprintf("user%d", i), "sunshine", "198.51.100.77").status]++
	}
	fmt.Println("one password, 22 names, one address:", seen[401], "refused,", seen[429], "stopped")
}
