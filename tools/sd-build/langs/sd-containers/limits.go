//@note The two programs inside are this same program, started again with the word hungry or busy. Go prints the signal SIGKILL as the word killed.
// Two promises that the Linux kernel keeps for every container: how much memory, and how much processor time.
package main

import (
	"bytes"
	"errors"
	"fmt"
	"io/fs"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"time"
)

const root = "/sys/fs/cgroup"

// v2 is true on newer systems. Older ones have version 1.
//@ Newer systems have cgroup version 2 with other file names. The recording was made with version 1.
var v2 = exists(root + "/cgroup.controllers")

func exists(path string) bool {
	_, err := os.Stat(path)
	return !errors.Is(err, fs.ErrNotExist)
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func write(path string, text any) {
	must(os.WriteFile(path, []byte(fmt.Sprint(text)), 0o644))
}

func group(kind, name string) string {
	path := filepath.Join(root, kind, name)
	if v2 {
		path = filepath.Join(root, name)
		//@ Version 2 must first be told which kinds of limits the groups below may use.
		write(root+"/cgroup.subtree_control", "+"+kind)
	}
	must(os.MkdirAll(path, 0o755))
	return path
}

// runIn returns how the program ended and the lines that it printed.
func runIn(path, program string) (syscall.WaitStatus, []string) {
	me, err := os.Executable()
	must(err)
	child := exec.Command(me, program)
	//@ The child waits for a line of input, so that it is in the group before it starts to work.
	start, err := child.StdinPipe()
	must(err)
	var out bytes.Buffer
	child.Stdout = &out
	must(child.Start())
	write(path+"/cgroup.procs", child.Process.Pid)
	fmt.Fprintln(start, "go")
	child.Wait() // an error here only says that the program was ended, and we ask for the signal below
	return child.ProcessState.Sys().(syscall.WaitStatus), strings.Fields(out.String())
}

func hungry() {
	var held [][]byte
	for range 20 {
		//@ The bytes are really written, so that they really occupy memory.
		held = append(held, bytes.Repeat([]byte("x"), 10_000_000)) // ten million bytes, really written
		fmt.Println(len(held) * 10)
	}
}

func busy() {
	for start := time.Now(); time.Since(start) < 3*time.Second; {
	}
	var usage syscall.Rusage
	//@ Getrusage counts only the time in which the program really had a processor.
	must(syscall.Getrusage(syscall.RUSAGE_SELF, &usage))
	fmt.Printf("%.1f\n", time.Duration(usage.Utime.Nano()+usage.Stime.Nano()).Seconds())
}

func pauses(cpu string) int {
	text, err := os.ReadFile(cpu + "/cpu.stat")
	must(err)
	_, rest, _ := strings.Cut(string(text), "nr_throttled ")
	n, err := strconv.Atoi(strings.Fields(rest)[0])
	must(err)
	return n
}

func main() {
	if len(os.Args) > 1 {
		fmt.Scanln() // wait for the start signal
		map[string]func(){"hungry": hungry, "busy": busy}[os.Args[1]]()
		return
	}
	mem := group("memory", "sd-memory")
	limit := mem + "/memory.limit_in_bytes"
	if v2 {
		limit = mem + "/memory.max"
	}
	//@ The limit is one number in one file.
	write(limit, 100_000_000)
	ending, lines := runIn(mem, "hungry")
	fmt.Println("memory limit 100 MB, the program wants 200 MB")
	fmt.Println("   last size it reported:", lines[len(lines)-1], "MB")
	fmt.Println("   it ended with signal:", ending.Signal())

	cpu := group("cpu", "sd-cpu")
	//@ So many thousandths of a second of work in each tenth of a second.
	for _, share := range []int{100, 50, 20} { // thousandths of a second in each tenth of a second
		if v2 {
			write(cpu+"/cpu.max", fmt.Sprint(share*1000, " 100000"))
		} else {
			write(cpu+"/cpu.cfs_quota_us", share*1000)
		}
		//@ The kernel counts how many periods ended with a forced pause.
		before := pauses(cpu)
		_, lines := runIn(cpu, "busy")
		stopped := "hardly ever"
		if pauses(cpu)-before > 5 {
			stopped = "often"
		}
		fmt.Printf("limit %3d ms of every 100 ms: 3 seconds on the clock, about %s s of work, stopped %s\n", share, lines[0], stopped)
	}
	must(os.Remove(mem))
	must(os.Remove(cpu))
}
