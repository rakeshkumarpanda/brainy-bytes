// 2.6 Rate limiting and load shedding
// Program "drill" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/redis/go-redis/v9.
// Run it with go run drill.go.

// Two parts of the drill: fewer trips to Redis with small loans of tokens, and what happens when Redis is gone.
package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/redis/go-redis/v9"
)

const limit = 1000 // requests per minute for one customer

// Server is an app server that borrows tokens in packets and spends them from its own memory.
type Server struct {
	r                   *redis.Client
	packet, mine, trips int
}

func (s *Server) Allow(ctx context.Context, customer string) bool {
	if s.mine == 0 {
		s.trips++
		taken, err := s.r.IncrBy(ctx, fmt.Sprintf("minute:%d:%s", s.packet, customer), int64(s.packet)).Result()
		if err != nil {
			log.Fatal(err)
		}
		s.mine = max(0, min(s.packet, limit-(int(taken)-s.packet)))
	}
	if s.mine > 0 {
		s.mine--
		return true
	}
	return false
}

func guarded(ctx context.Context, r *redis.Client, customer string) (bool, string) {
	count, err := r.Incr(ctx, "minute:"+customer).Result()
	if err != nil {
		return true, "let through, " + err.Error() // fail open, and count it for the alarm
	}
	return count <= limit, "decided by Redis"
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

	fmt.Println("packet   allowed of 990   trips to Redis   tokens left unused in servers")
	for _, packet := range []int{1, 10, 100} {
		var fleet []*Server
		for range 8 {
			fleet = append(fleet, &Server{r: r, packet: packet})
		}
		allowed, trips, left := 0, 0, 0
		for i := range 990 {
			if fleet[i%8].Allow(ctx, "asha") {
				allowed++
			}
		}
		for _, s := range fleet {
			trips += s.trips
			left += s.mine
		}
		fmt.Printf("%6d %16d %16d %16d\n", packet, allowed, trips, left)
	}

	gone := redis.NewClient(&redis.Options{
		Addr: "127.0.0.1:1", DialTimeout: 50 * time.Millisecond, ReadTimeout: 50 * time.Millisecond, MaxRetries: -1, DialerRetries: 1,
	})
	defer gone.Close()
	start := time.Now()
	ok, why := guarded(ctx, gone, "asha")
	fmt.Println("Redis is gone:", ok, why, "  in less than 60 ms:", time.Since(start) < 60*time.Millisecond)
}
