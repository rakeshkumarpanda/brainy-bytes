// 4.1 The trouble with distributed systems
// Program "lost_reply" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run lost_reply.go.

// The money moves, and the answer gets lost. What does the client know, and what may it do?
package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strconv"
	"sync"
	"syscall"
	"time"
)

type Order struct {
	Amount int `json:"amount"`
}

type Bank struct {
	mu        sync.Mutex
	asha      int               // her balance
	answers   map[string]string // request key -> the answer that was given for it
	loseReply map[int]bool
	seen      int
}

func (b *Bank) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	var order Order
	if err := json.NewDecoder(r.Body).Decode(&order); err != nil {
		http.Error(w, err.Error(), http.StatusBadRequest)
		return
	}
	b.mu.Lock()
	defer b.mu.Unlock()
	b.seen++
	key := r.Header.Get("Request-Key")
	text, before := b.answers[key]
	if !before {
		b.asha -= order.Amount
		text = fmt.Sprintf(`{"left": %d}`, b.asha)
		if key != "" {
			b.answers[key] = text
		}
	}
	if b.loseReply[b.seen] {
		panic(http.ErrAbortHandler)
	}
	fmt.Fprint(w, text)
}

func (b *Bank) Balance() int {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.asha
}

// accident says that the answer to the request with this number will get lost.
func (b *Bank) accident(number, balance int) {
	b.mu.Lock()
	defer b.mu.Unlock()
	b.loseReply[number] = true
	b.asha = balance
}

var client = &http.Client{Timeout: 2 * time.Second, Transport: &http.Transport{DisableKeepAlives: true}}

func pay(port, amount int, key string) string {
	body, err := json.Marshal(Order{amount})
	must(err)
	request, err := http.NewRequest("POST", fmt.Sprintf("http://127.0.0.1:%d/pay", port), bytes.NewReader(body))
	must(err)
	if key != "" {
		request.Header.Set("Request-Key", key)
	}
	answer, err := client.Do(request)
	if err != nil {
		return fmt.Sprintf("no answer (%v)", errors.Unwrap(err))
	}
	defer answer.Body.Close()
	text, err := io.ReadAll(answer.Body)
	must(err)
	return "answer " + string(text)
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func main() {
	port := 8601
	if text := os.Getenv("SD_HTTP_PORT"); text != "" {
		var err error
		port, err = strconv.Atoi(text)
		must(err)
	}
	listener, err := net.Listen("tcp", fmt.Sprintf("127.0.0.1:%d", port))
	must(err)
	bank := &Bank{asha: 1000, answers: map[string]string{}, loseReply: map[int]bool{}}
	server := &http.Server{Handler: bank}
	go server.Serve(listener)
	defer server.Close()

	_, err = net.DialTimeout("tcp", fmt.Sprintf("127.0.0.1:%d", port+1), 2*time.Second)
	if errors.Is(err, syscall.ECONNREFUSED) {
		fmt.Println("1. never reached:   refused, so nothing happened. Balance", bank.Balance())
	}

	bank.accident(1, 1000)
	fmt.Println("2. pay 100:        ", pay(port, 100, ""), "| balance on the server", bank.Balance())
	fmt.Println("   tried again:    ", pay(port, 100, ""), "| balance on the server", bank.Balance())

	bank.accident(3, 1000)
	fmt.Println("3. pay 100 with key", pay(port, 100, "order-7"), "| balance on the server", bank.Balance())
	fmt.Println("   tried again:    ", pay(port, 100, "order-7"), "| balance on the server", bank.Balance())
	fmt.Println("   a new order:    ", pay(port, 100, "order-8"), "| balance on the server", bank.Balance())
}
