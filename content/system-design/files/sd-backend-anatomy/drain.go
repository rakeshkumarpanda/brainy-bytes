// 6.6 Anatomy of a production service
// Program "drain" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run drain.go.

// A real server process gets a real SIGTERM while requests arrive. A second copy takes over.
// The client plays the load balancer, and hears of the stop only half a second later.
package main

import (
	"bufio"
	"cmp"
	"context"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"os/exec"
	"os/signal"
	"slices"
	"strconv"
	"syscall"
	"time"
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func work(w http.ResponseWriter, _ *http.Request) {
	time.Sleep(200 * time.Millisecond) // every request takes 0.2 s
	fmt.Fprint(w, "ok")
}

func serve(port, how string) {
	server := &http.Server{Handler: http.HandlerFunc(work)}
	listener := must(net.Listen("tcp", "127.0.0.1:"+port))
	signals := make(chan os.Signal, 1)
	signal.Notify(signals, syscall.SIGTERM)
	go server.Serve(listener)
	fmt.Println("ready")
	<-signals
	if how == "at once" {
		os.Exit(1) // gone, in the middle of everything
	}
	if how == "wait and finish" {
		time.Sleep(800 * time.Millisecond) // the news needs time to spread
	}
	if err := server.Shutdown(context.Background()); err != nil {
		log.Fatal(err)
	}
}

func start(port int, how string) *exec.Cmd {
	copy := exec.Command(must(os.Executable()), strconv.Itoa(port), how)
	copy.Stderr = os.Stderr
	says := must(copy.StdoutPipe())
	if err := copy.Start(); err != nil {
		log.Fatal(err)
	}
	must(bufio.NewReader(says).ReadString('\n')) // wait until it is ready
	return copy
}

var client = http.Client{Timeout: 5 * time.Second, Transport: &http.Transport{DisableKeepAlives: true}}

func ask(port int) string {
	response, err := client.Get(fmt.Sprintf("http://127.0.0.1:%d/", port))
	if err == nil {
		defer response.Body.Close()
		_, err = io.ReadAll(response.Body)
	}
	switch {
	case errors.Is(err, syscall.ECONNREFUSED):
		return "refused"
	case err != nil:
		return "cut off"
	}
	return "served"
}

func story(how string, port int) {
	old, fresh := start(port, how), start(port+3, how)
	answers, sent, told := make(chan string), 0, false
	begin := time.Now()
	for time.Since(begin) < 1500*time.Millisecond {
		now := time.Since(begin)
		if now > 400*time.Millisecond && !told {
			if err := old.Process.Signal(syscall.SIGTERM); err != nil {
				log.Fatal(err)
			}
			told = true
		}
		target := port
		if now >= 900*time.Millisecond { // the balancer knows it 0.5 s after the signal
			target = port + 3
		}
		go func() { answers <- ask(target) }()
		sent++
		time.Sleep(50 * time.Millisecond)
	}
	var results []string
	for range sent {
		results = append(results, <-answers)
	}
	old.Wait()
	fresh.Process.Kill()
	fresh.Wait()
	some := func(what string) string {
		if slices.Contains(results, what) {
			return "some"
		}
		return "none"
	}
	lost := slices.ContainsFunc(results, func(result string) bool { return result != "served" })
	fmt.Printf("%-16s refused: %s, cut off: %s, all requests served: %t\n", how, some("refused"), some("cut off"), !lost)
}

func main() {
	if len(os.Args) > 1 {
		serve(os.Args[1], os.Args[2])
		return
	}
	port := must(strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")))
	for _, how := range []string{"at once", "finish", "wait and finish"} {
		story(how, port)
	}
}
