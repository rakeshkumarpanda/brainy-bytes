// 6.8 Monolith to microservices and back
// Program "distance" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run distance.go.

// The same question three times: to a function, to a program on the same computer, and to one that is sometimes away.
package main

import (
	"cmp"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"math"
	"net"
	"net/http"
	"os"
	"strings"
	"time"
)

type answer struct {
	Price int `json:"price"`
}

var prices = map[string]int{"book": 20, "pen": 2}

func price(item string) int {
	return prices[item]
}

func priceService(w http.ResponseWriter, r *http.Request) {
	item := strings.TrimPrefix(r.URL.Path, "/")
	if err := json.NewEncoder(w).Encode(answer{price(item)}); err != nil {
		log.Println("the answer could not be sent:", err)
	}
}

var client = &http.Client{Timeout: 2 * time.Second}

func ask(address, item string) (int, error) {
	response, err := client.Get("http://" + address + "/" + item)
	if err != nil {
		return 0, err
	}
	defer response.Body.Close()
	var a answer
	err = json.NewDecoder(response.Body).Decode(&a)
	return a.Price, err
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func main() {
	address := "127.0.0.1:" + cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")
	listener, err := net.Listen("tcp", address)
	must(err)
	server := &http.Server{Handler: http.HandlerFunc(priceService)}
	go server.Serve(listener)

	const N = 2000
	total, totalFar := 0, 0
	start := time.Now()
	for range N {
		total += price("book")
	}
	near := time.Since(start)

	_, err = ask(address, "book") // open the connection before the clock starts
	must(err)
	start = time.Now()
	for range N {
		p, err := ask(address, "book")
		must(err)
		totalFar += p
	}
	far := time.Since(start)

	fmt.Println("same answer:", total == totalFar)
	fmt.Printf("function call: %8.3f microseconds\n", near.Seconds()/N*1e6)
	fmt.Printf("HTTP call:     %8.0f microseconds, over a network add the travel time\n", far.Seconds()/N*1e6)
	fmt.Printf("factor: more than %.0f\n", math.Pow(10, math.Floor(math.Log10(far.Seconds()/near.Seconds()))))

	must(server.Close()) // the price service is gone
	fmt.Println("function:", price("pen"))
	p, err := ask(address, "pen")
	if err != nil {
		fmt.Println("service:", errors.Unwrap(errors.Unwrap(errors.Unwrap(err))))
		return
	}
	fmt.Println("service:", p)
}
