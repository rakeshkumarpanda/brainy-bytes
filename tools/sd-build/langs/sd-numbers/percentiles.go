//@note The web server of Go collects the headers and a short body and sends them in one piece by itself, so this version needs no line like wbufsize = -1.
//@varies Every request is timed on your computer, so the times differ a little. The 15 slow requests are other ones than in Python.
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
	//@ A fixed seed picks the same 15 slow requests on every run. This is 1.5 percent of all requests.
	slowPaths := rand.New(rand.NewPCG(7, 7)).Perm(1000)[:15]

	service := func(w http.ResponseWriter, r *http.Request) {
		n, _ := strconv.Atoi(strings.Trim(r.URL.Path, "/"))
		//@ 50 ms on the slow path, 1 ms on the fast one.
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
		//@ Time each request from the client side, which is what a user feels.
		start := time.Now()
		resp, err := http.Get(fmt.Sprintf("http://%s/%d", address, n))
		must(err)
		//@ When the body is read to its end and closed, the client keeps the connection open for the next request.
		_, err = io.ReadAll(resp.Body)
		must(err)
		resp.Body.Close()
		took := time.Since(start)
		times = append(times, took)
		sum += took
	}

	slices.Sort(times)
	//@ Nearest rank percentile on the sorted times.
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
