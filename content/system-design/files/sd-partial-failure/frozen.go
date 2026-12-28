// 4.1 The trouble with distributed systems
// Program "frozen" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run frozen.go.

// A program checks that it may work, is frozen by the operating system, and then works on without noticing.
package main

import (
	"bufio"
	"fmt"
	"log"
	"os"
	"os/exec"
	"strconv"
	"syscall"
	"time"
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// worker may work until a moment on the shared clock. It checks first, then writes.
func worker(until time.Time, careful bool) {
	if !time.Now().Before(until) {
		return
	}
	fmt.Println("checked")
	for a := time.Now(); time.Since(a) < 300*time.Millisecond; { // prepares the write. The freeze happens in here
	}
	late := time.Since(until).Seconds()
	switch {
	case careful && late >= 0:
		fmt.Printf("checked once more, %.1f s too late, and did not write\n", late)
	case late > 0:
		fmt.Printf("wrote %.1f s after its right had ended\n", late)
	default:
		fmt.Println("wrote in time")
	}
}

func trial(freeze time.Duration, careful bool) string {
	self, err := os.Executable()
	must(err)
	until := time.Now().Add(time.Second) // the right lasts one second
	child := exec.Command(self, strconv.FormatInt(until.UnixNano(), 10), strconv.FormatBool(careful))
	child.Stderr = os.Stderr
	pipe, err := child.StdoutPipe()
	must(err)
	must(child.Start())
	line := bufio.NewScanner(pipe)
	line.Scan() // it has checked
	if freeze > 0 {
		must(child.Process.Signal(syscall.SIGSTOP)) // as a full garbage collection or a paused VM would do
		time.Sleep(freeze)
		must(child.Process.Signal(syscall.SIGCONT))
	}
	line.Scan()
	said := line.Text()
	must(child.Wait())
	return said
}

func main() {
	if len(os.Args) == 3 {
		until, err := strconv.ParseInt(os.Args[1], 10, 64)
		must(err)
		worker(time.Unix(0, until), os.Args[2] == "true")
		return
	}
	fmt.Println("not frozen:             ", trial(0, false))
	fmt.Println("frozen for 2 s:         ", trial(2*time.Second, false))
	fmt.Println("frozen, checks again:   ", trial(2*time.Second, true))
}
