// 1.3 Latency numbers, percentiles and estimation
// Program "percentiles" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run percentiles.go.

// 1,000 real requests to a local server. Most answer at once, a few hit a slow path, as real services do.
package main

import (
	"cmp"
	"fmt"
	"io"
	"log"
	"math"
	"math/rand/v2"
	"net"
	"net/http"
	"os"
	"slices"
	"strconv"
	"strings"
	"time"
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func ms(d time.Duration) float64 {
	return float64(d.Microseconds()) / 1000
}

func main() {
	address := "127.0.0.1:" + cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")
	slowPaths := rand.New(rand.NewPCG(7, 7)).Perm(1000)[:15]

	service := func(w http.ResponseWriter, r *http.Request) {
		n, _ := strconv.Atoi(strings.Trim(r.URL.Path, "/"))
		if slices.Contains(slowPaths, n) {
			time.Sleep(50 * time.Millisecond)
		} else {
			time.Sleep(time.Millisecond)
		}
		fmt.Fprint(w, "ok")
	}
	listener, err := net.Listen("tcp", address)
	must(err)
	server := &http.Server{Handler: http.HandlerFunc(service)}
	go server.Serve(listener)
	defer server.Close()

	var times []time.Duration
	var sum time.Duration
	for n := range 1000 {
		start := time.Now()
		resp, err := http.Get(fmt.Sprintf("http://%s/%d", address, n))
		must(err)
		_, err = io.ReadAll(resp.Body)
		must(err)
		resp.Body.Close()
		took := time.Since(start)
		times = append(times, took)
		sum += took
	}

	slices.Sort(times)
	pct := func(p float64) time.Duration {
		return times[max(0, int(math.Ceil(p*float64(len(times))/100))-1)]
	}
	slow := 0
	for _, t := range times {
		if t > 25*time.Millisecond {
			slow++
		}
	}
	fmt.Printf("requests %d, mean %.1f ms\n", len(times), ms(sum)/float64(len(times)))
	for _, p := range []float64{50, 90, 99, 99.9} {
		fmt.Printf("p%-5v %6.1f ms\n", p, ms(pct(p)))
	}
	fmt.Printf("max    %6.1f ms\n", ms(times[len(times)-1]))
	fmt.Println("slow requests:", slow)
}
