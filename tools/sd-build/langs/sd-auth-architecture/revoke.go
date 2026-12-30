//@note The call Receive waits until Redis has confirmed the subscription, so no sleep is needed at the start. A goroutine listens while the checks go on, so a mutex protects the map.
// Taking a right back: a version number for each user, pushed to every service, so that tokens stay checkable without questions.
package main

import (
	"cmp"
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"os"
	"strings"
	"sync"
	"time"

	"github.com/redis/go-redis/v9"
)

const ttl = 600

var (
	ctx = context.Background()
	r   *redis.Client
	key = []byte("only for this example")
)

type Claims struct {
	Sub string `json:"sub"`
	Ver int    `json:"ver"`
	Exp int    `json:"exp"`
}

type News struct {
	User string `json:"user"`
	Ver  int    `json:"ver"`
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func seal(body string) string {
	mac := hmac.New(sha256.New, key)
	mac.Write([]byte(body))
	return hex.EncodeToString(mac.Sum(nil))
}

func token(user string, now int) string { // made by the login server
	//@ The present version goes into the token when it is made.
	version, err := r.Get(ctx, "ver:"+user).Int()
	if errors.Is(err, redis.Nil) {
		version, err = 1, nil
	}
	must(err)
	text, err := json.Marshal(Claims{user, version, now + ttl})
	must(err)
	body := base64.RawURLEncoding.EncodeToString(text)
	return body + "." + seal(body)
}

func revoke(user string, now int) {
	must(r.SetNX(ctx, "ver:"+user, 1, 0).Err())
	version, err := r.Incr(ctx, "ver:"+user).Result()
	must(err)
	//@ For services that start later. After the end of the last old token the entry is no longer needed.
	must(r.ZAdd(ctx, "revoked", redis.Z{Score: float64(now + ttl), Member: user}).Err()) // after that time all old tokens are dead anyway
	text, err := json.Marshal(News{user, int(version)})
	must(err)
	must(r.Publish(ctx, "revoked", text).Err())
}

type Service struct {
	lock  sync.RWMutex
	least map[string]int
}

func newService(listens bool) *Service {
	s := &Service{least: map[string]int{}}
	if listens {
		bus := r.Subscribe(ctx, "revoked")
		//@ The other way round, a message between loading and listening would be lost.
		_, err := bus.Receive(ctx) // first listen, then load, so that nothing falls between
		must(err)
		go s.hear(bus.Channel())
		users, err := r.ZRange(ctx, "revoked", 0, -1).Result()
		must(err)
		for _, user := range users {
			version, err := r.Get(ctx, "ver:"+user).Int()
			must(err)
			s.learn(News{user, version})
		}
	}
	return s
}

func (s *Service) hear(messages <-chan *redis.Message) {
	for m := range messages {
		var news News
		if err := json.Unmarshal([]byte(m.Payload), &news); err != nil {
			log.Print(err)
			continue
		}
		s.learn(news)
	}
}

func (s *Service) learn(news News) {
	s.lock.Lock()
	defer s.lock.Unlock()
	//@ Messages can come twice or in the wrong order. The larger number wins.
	s.least[news.User] = max(news.Ver, s.least[news.User])
}

func (s *Service) check(token string, now int) string {
	body, seen, _ := strings.Cut(token, ".")
	if !hmac.Equal([]byte(seen), []byte(seal(body))) {
		return "401 seal"
	}
	text, err := base64.RawURLEncoding.DecodeString(body)
	var c Claims
	if err != nil || json.Unmarshal(text, &c) != nil {
		return "401 not a token"
	}
	if now >= c.Exp {
		return "401 too old"
	}
	s.lock.RLock()
	defer s.lock.RUnlock()
	//@ The whole check: one look into a map.
	if c.Ver < s.least[c.Sub] { // a look into local memory, no question over the network
		return "401 taken back"
	}
	return "200"
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	r = redis.NewClient(options)
	defer r.Close()

	deaf, orders := newService(false), newService(true)
	asha, ben := token("asha", 0), token("ben", 0)
	fmt.Println("minute 0   deaf:", deaf.check(asha, 0), "| listening:", orders.check(asha, 0))
	revoke("asha", 60)
	time.Sleep(200 * time.Millisecond)
	fmt.Println("minute 1   Asha is dismissed. deaf:", deaf.check(asha, 61), "| listening:", orders.check(asha, 61), "| ben:", orders.check(ben, 61))
	late := newService(true)
	fmt.Println("a service that starts now:", late.check(asha, 62))
	fresh := token("asha", 120)
	fmt.Println("minute 2   she is hired again, new token:", orders.check(fresh, 121), "| the old one:", orders.check(asha, 121))
	fmt.Println("minute 10  the old one is dead anyway. deaf:", deaf.check(asha, 600))
	forgotten, err := r.ZRemRangeByScore(ctx, "revoked", "-inf", "720").Result()
	must(err)
	fmt.Println("entries that can be forgotten at minute 12:", forgotten)
}
