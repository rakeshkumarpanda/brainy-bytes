// 7.7 Compute, autoscaling and cost
// Program "blind" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run blind.go.

// Four connections to the database, and more and more customers. What does the processor meter show?
package main

import (
	"context"
	"fmt"
	"log"
	"math"
	"os"
	"sync"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
)

// Each question keeps the database connection for 0.1 s.
const connections, work = 4, 0.1

var (
	ctx  = context.Background()
	pool = make(chan *pgx.Conn, connections)
)

// processorTime returns how long this program has used a processor so far.
func processorTime() time.Duration {
	var usage syscall.Rusage
	if err := syscall.Getrusage(syscall.RUSAGE_SELF, &usage); err != nil {
		log.Fatal(err)
	}
	return time.Duration(usage.Utime.Nano() + usage.Stime.Nano())
}

func round(rate, seconds int) (share float64, longest time.Duration, most int) {
	var requests sync.WaitGroup
	var lock sync.Mutex
	inside := 0
	request := func() {
		arrived := time.Now()
		c := <-pool // wait here until a connection is free
		waited := time.Since(arrived)
		_, err := c.Exec(ctx, "SELECT pg_sleep($1)", work) // the database works, our own processor does nothing
		if err != nil {
			log.Fatal(err)
		}
		pool <- c
		lock.Lock()
		defer lock.Unlock()
		longest = max(longest, waited)
		inside--
	}
	cpu, start := processorTime(), time.Now()
	for i := range rate * seconds {
		time.Sleep(time.Until(start.Add(time.Duration(i) * time.Second / time.Duration(rate))))
		lock.Lock()
		inside++
		most = max(most, inside)
		lock.Unlock()
		requests.Go(request)
	}
	requests.Wait()
	share = float64(processorTime()-cpu) / float64(time.Since(start))
	return share, longest, most
}

func main() {
	for range connections {
		c, err := pgx.Connect(ctx, os.Getenv("SD_PG_DSN"))
		if err != nil {
			log.Fatal(err)
		}
		defer c.Close(ctx)
		pool <- c
	}
	fmt.Printf("room for %.0f requests per second\n", connections/work)
	for _, rate := range []int{20, 60} {
		share, wait, most := round(rate, 3)
		processor, waited, inside := "busy", "under 0.1 s", "under 10"
		if share < 0.25 {
			processor = "below 25%"
		}
		if wait >= 100*time.Millisecond {
			waited = fmt.Sprintf("about %.0f s", wait.Seconds())
		}
		if most >= 10 {
			inside = fmt.Sprintf("about %.0f", 10*math.Round(float64(most)/10))
		}
		fmt.Printf("%d per second: processor %s, longest wait %s, most requests inside at once: %s\n", rate, processor, waited, inside)
	}
}
