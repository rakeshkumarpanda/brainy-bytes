// 7.7 Compute, autoscaling and cost
// Program "functions" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run functions.go.

// A tiny function platform: it starts a process when no free one is there, keeps it warm, and uses it again.
package main

import (
	"bufio"
	"fmt"
	"io"
	"log"
	"os"
	"os/exec"
	"sync"
	"time"
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

// worker is one environment. This part runs in a process of its own.
func worker() {
	time.Sleep(400 * time.Millisecond) // load libraries, open connections: the start that somebody must wait for
	fmt.Println("ready")
	for requests := bufio.NewScanner(os.Stdin); requests.Scan(); {
		time.Sleep(100 * time.Millisecond)
		fmt.Println("done")
	}
}

type environment struct {
	process  *exec.Cmd
	requests io.WriteCloser
	answers  *bufio.Reader
}

type platform struct {
	sync.Mutex
	free    []*environment
	started int
}

func newPlatform(prepared int) *platform {
	p := &platform{}
	for range prepared {
		p.free = append(p.free, p.start())
	}
	return p
}

func (p *platform) start() *environment {
	p.Lock()
	p.started++
	p.Unlock()
	process := exec.Command(must(os.Executable()), "worker")
	e := &environment{process, must(process.StdinPipe()), bufio.NewReader(must(process.StdoutPipe()))}
	if err := process.Start(); err != nil {
		log.Fatal(err)
	}
	must(e.answers.ReadString('\n')) // wait until it says ready
	return e
}

// take returns a free environment, or nil if there is none.
func (p *platform) take() *environment {
	p.Lock()
	defer p.Unlock()
	if len(p.free) == 0 {
		return nil
	}
	e := p.free[len(p.free)-1]
	p.free = p.free[:len(p.free)-1]
	return e
}

// call answers one request and says whether it met a cold start.
func (p *platform) call() (cold bool) {
	e := p.take() // one request in one process at a time
	if e == nil {
		cold = true
		e = p.start()
	}
	must(fmt.Fprintln(e.requests, "go"))
	must(e.answers.ReadString('\n'))
	p.Lock()
	defer p.Unlock()
	p.free = append(p.free, e)
	return cold
}

func (p *platform) close() {
	for _, e := range p.free {
		e.requests.Close()
		e.process.Wait()
	}
}

func crowd(p *platform, n int) (cold int, slowest time.Duration) {
	var visitors sync.WaitGroup
	var lock sync.Mutex
	for range n {
		visitors.Go(func() {
			start := time.Now()
			wasCold := p.call()
			took := time.Since(start)
			lock.Lock()
			defer lock.Unlock()
			slowest = max(slowest, took)
			if wasCold {
				cold++
			}
		})
	}
	visitors.Wait()
	return cold, slowest
}

func main() {
	if len(os.Args) > 1 {
		worker()
		return
	}
	crowds := []struct {
		name string
		n    int
	}{{"a first visitor", 1}, {"the next one", 1}, {"a crowd of 4", 4}, {"the same crowd again", 4}, {"a crowd of 6", 6}}
	for _, prepared := range []int{0, 4} {
		p := newPlatform(prepared)
		fmt.Println(prepared, "processes were started beforehand")
		for _, c := range crowds {
			cold, slowest := crowd(p, c.n)
			answer := "below"
			if slowest > 400*time.Millisecond {
				answer = "above"
			}
			fmt.Printf("   %-21s cold starts: %d, slowest answer %s 0.4 s\n", c.name, cold, answer)
		}
		fmt.Println("   processes started in all:", p.started)
		p.close()
	}
}
