//@note The program starts itself again as the store. The method Kill of Go sends the same signal as kill -9.
//@varies The random numbers are others than those of Python, so the saboteur strikes at other places and the counts differ. The verdict is the same, the early store loses confirmed numbers and the late one loses none.
// The method of Jepsen in small: a real process, a saboteur with kill -9, a history, and an examiner.
package main

import (
	"bufio"
	"fmt"
	"io"
	"log"
	"math/rand/v2"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"strings"
)

func store(path, mode string) {
	f, err := os.OpenFile(path, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o600)
	must(err)
	waiting := []string{}
	write := func() {
		_, err := f.WriteString(strings.Join(waiting, ""))
		must(err)
		waiting = nil
	}
	lines := bufio.NewScanner(os.Stdin)
	for lines.Scan() {
		word, n, _ := strings.Cut(lines.Text(), " ")
		if word == "read" {
			write()
			text, err := os.ReadFile(path)
			must(err)
			fmt.Println(strings.Join(strings.Fields(string(text)), ","))
			continue
		}
		waiting = append(waiting, n+"\n")
		//@ Late: write each number before the ok. Early: collect five first.
		if mode == "late" || len(waiting) == 5 { // late: write first, confirm afterwards
			write()
		}
		fmt.Println("ok")
	}
}

type process struct {
	cmd     *exec.Cmd
	in      io.WriteCloser
	answers *bufio.Reader
}

func start(path, mode string) *process {
	self, err := os.Executable()
	must(err)
	cmd := exec.Command(self, path, mode)
	in, err := cmd.StdinPipe()
	must(err)
	out, err := cmd.StdoutPipe()
	must(err)
	must(cmd.Start())
	return &process{cmd, in, bufio.NewReader(out)}
}

func (p *process) say(text string) string {
	_, err := fmt.Fprintln(p.in, text)
	must(err)
	answer, err := p.answers.ReadString('\n')
	must(err)
	return strings.TrimSpace(answer)
}

type operation struct {
	n      int
	answer string
}

func test(mode string, seed uint64) (history []operation, final []int) {
	rng := rand.New(rand.NewPCG(seed, seed))
	folder, err := os.MkdirTemp("", "store")
	must(err)
	defer os.RemoveAll(folder)
	path := filepath.Join(folder, "store.txt")
	p := start(path, mode)
	for n := 1; n <= 100; n++ {
		request := fmt.Sprintf("add %d", n)
		//@ In five of a hundred cases the saboteur strikes in the middle of a request.
		if rng.Float64() < 0.05 { // the saboteur
			_, err := fmt.Fprintln(p.in, request)
			must(err)
			must(p.cmd.Process.Kill())                         // no goodbye, the process is gone
			p.cmd.Wait()                                       // it gives the error "signal: killed", and that is what we wanted
			//@ The honest third answer.
			history = append(history, operation{n, "unknown"}) // we do not know, and we say so
			p = start(path, mode)
		} else {
			history = append(history, operation{n, p.say(request)})
		}
	}
	for text := range strings.SplitSeq(p.say("read"), ",") {
		var n int
		_, err := fmt.Sscan(text, &n)
		must(err)
		final = append(final, n)
	}
	must(p.in.Close())
	must(p.cmd.Wait())
	return history, final
}

type verdict struct {
	confirmed, unknown int
	lost, invented     []int
}

func examine(history []operation, final []int) verdict {
	var v verdict
	sent := map[int]bool{}
	for _, op := range history {
		sent[op.n] = true
		if op.answer != "ok" {
			v.unknown++
			continue
		}
		v.confirmed++
		//@ Confirmed and not there. This is the broken promise.
		if !slices.Contains(final, op.n) {
			v.lost = append(v.lost, op.n)
		}
	}
	for _, n := range final {
		//@ There, although nobody ever sent it.
		if !sent[n] {
			v.invented = append(v.invented, n)
		}
	}
	return v
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func main() {
	if len(os.Args) == 3 {
		store(os.Args[1], os.Args[2])
		return
	}
	for _, mode := range []string{"early", "late"} {
		fmt.Printf("%s %+v\n", mode, examine(test(mode, 7)))
	}
}
