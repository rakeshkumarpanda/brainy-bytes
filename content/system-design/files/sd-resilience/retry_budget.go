// 6.7 Resilience: when the neighbours are in trouble
// Program "retry_budget" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run retry_budget.go.

// A client with a retry budget against a real server that counts what it receives.
package main

import (
	"cmp"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"sync/atomic"
)

var address = "127.0.0.1:" + cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")

type Client struct {
	tries  int
	most   float64
	ratio  float64
	tokens float64
}

func newClient(tries int, most float64) *Client {
	return &Client{tries: tries, most: most, ratio: 0.1, tokens: most}
}

func (c *Client) once() bool {
	response, err := http.Get("http://" + address + "/")
	if err != nil {
		log.Fatal(err)
	}
	defer response.Body.Close()
	io.Copy(io.Discard, response.Body)
	return response.StatusCode == http.StatusOK
}

func (c *Client) get() bool {
	for range c.tries {
		ok := c.once()
		if c.most == 0 {
			if ok {
				return true
			}
			continue
		}
		if ok {
			c.tokens = min(c.most, c.tokens+c.ratio)
			return true
		}
		c.tokens = max(0, c.tokens-1)
		if c.tokens <= c.most/2 {
			return false
		}
	}
	return false
}

type Shop struct {
	received atomic.Int64
	broken   func(n int64) bool // decides whether request number n fails
}

func (s *Shop) ServeHTTP(w http.ResponseWriter, _ *http.Request) {
	if s.broken(s.received.Add(1)) {
		w.WriteHeader(http.StatusServiceUnavailable)
	}
}

func main() {
	listener, err := net.Listen("tcp", address)
	if err != nil {
		log.Fatal(err)
	}
	shop := &Shop{broken: func(int64) bool { return false }}
	server := &http.Server{Handler: shop}
	defer server.Close()
	go server.Serve(listener)

	days := []struct {
		name string
		rule func(n int64) bool
	}{
		{"one failure in 20", func(n int64) bool { return n%20 == 0 }},
		{"everything fails", func(int64) bool { return true }},
	}
	for _, day := range days {
		shop.broken = day.rule
		fmt.Println(day.name)
		for _, way := range []struct {
			name   string
			client *Client
		}{
			{"no retries at all", newClient(1, 0)},
			{"up to 4 tries", newClient(4, 0)},
			{"4 tries with a budget", newClient(4, 10)},
		} {
			shop.received.Store(0)
			good := 0
			for range 200 {
				if way.client.get() {
					good++
				}
			}
			fmt.Printf("  %-22s 200 clicks, %3d succeeded, the server received %d\n", way.name, good, shop.received.Load())
		}
	}
}
