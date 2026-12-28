//@note The strange programs are functions of this file, and each one runs in a new process that is this program started again with a name. A real judge would first compile the text that a stranger has sent. The new process sets the limits for itself with syscall.Setrlimit before the strange function begins.
// A tiny judge: run small programs of strangers with limits and compare their output. Linux or macOS, for learning only.
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"
)

//@ One second of work, three seconds on the clock.
const cpu, wall, memory, output = 1, 3 * time.Second, 512 * 1024 * 1024, 100_000 // seconds of work, time on the clock, bytes, bytes

func number() (n int) {
	fmt.Scan(&n)
	return n
}

var sent = []struct {
	name    string
	program func()
}{
	{"right", func() { n := number(); fmt.Println(n * (n + 1) / 2) }},
	{"wrong", func() { n := number(); fmt.Println(n * n / 2) }},
	{"never ends", func() {
		for {
		}
	}},
	{"sleeps", func() { time.Sleep(time.Minute) }},
	{"too hungry", func() { x := make([]byte, 2<<30); fmt.Println(len(x)) }},
	{"crashes", func() { var list []int; fmt.Println(list[number()]) }},
	{"talks too much", func() {
		for {
			fmt.Println(strings.Repeat("la", 1000))
		}
	}},
}

var tests = []struct{ given, wanted string }{{"10", "55"}, {"1", "1"}}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// limits runs in the new process, before the strange program begins.
func limits() {
	//@ Set in the new process, so the limits hold for the stranger and not for us.
	must(syscall.Setrlimit(syscall.RLIMIT_CPU, &syscall.Rlimit{Cur: cpu, Max: cpu}))
	must(syscall.Setrlimit(syscall.RLIMIT_AS, &syscall.Rlimit{Cur: memory, Max: memory}))
	//@ The largest file that it may write. Its output is a file.
	must(syscall.Setrlimit(syscall.RLIMIT_FSIZE, &syscall.Rlimit{Cur: output, Max: output}))
}

func judge(name string) string {
	self, err := os.Executable()
	must(err)
	for _, test := range tests {
		room, err := os.MkdirTemp("", "judge")
		must(err)
		defer os.RemoveAll(room)
		out, err := os.Create(filepath.Join(room, "out"))
		must(err)
		//@ The clock on the wall is watched from outside.
		ctx, cancel := context.WithTimeout(context.Background(), wall)
		defer cancel()
		var complaints strings.Builder
		p := exec.CommandContext(ctx, self, name)
		p.Stdin, p.Stdout, p.Stderr = strings.NewReader(test.given), out, &complaints
		p.Dir, p.Env = room, []string{}
		err = p.Run()
		must(out.Close())
		said, readErr := os.ReadFile(out.Name())
		must(readErr)

		var ending *exec.ExitError
		switch {
		case ctx.Err() != nil:
			return "time on the clock is over"
		case len(said) >= output: // before the next one, because an endless talker also works too long
			return "too much output"
		case errors.As(err, &ending) && ending.Sys().(syscall.WaitStatus).Signaled():
			//@ The system ended the process because the work took too long.
			return "time of the processor is over"
		case strings.Contains(complaints.String(), "out of memory"):
			return "memory is over"
		case err != nil:
			return "stopped with an error"
		//@ Compare only after all limits are checked.
		case strings.TrimSpace(string(said)) != test.wanted:
			return "wrong answer for " + test.given
		}
	}
	return "accepted"
}

func main() {
	if len(os.Args) > 1 { // we are the strange program
		limits()
		for _, s := range sent {
			if s.name == os.Args[1] {
				s.program()
			}
		}
		return
	}
	start := time.Now()
	for _, s := range sent {
		fmt.Printf("%-15s %s\n", s.name, judge(s.name))
	}
	fmt.Println("the judge itself is still alive:", time.Since(start) < 30*time.Second)
}
