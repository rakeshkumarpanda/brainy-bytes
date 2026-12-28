//@note The value 0 for most stands for a client without a budget. The package net/http never repeats a request because of its status code.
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
		//@ The client without a budget goes on, whatever happens.
		if c.most == 0 {
			if ok {
				return true
			}
			continue
		}
		if ok {
			//@ A success earns a tenth of a token.
			c.tokens = min(c.most, c.tokens+c.ratio)
			return true
		}
		//@ A failure costs a whole one.
		c.tokens = max(0, c.tokens-1)
		//@ Half empty: report the failure and do not repeat.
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
	//@ The server counts every request, wanted or not.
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
		//@ A normal day with small accidents, and a day on which nothing works.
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
