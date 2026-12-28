//@note A worker is this same program, started as a second process with os/exec. Its standard input and output are the line to the coordinator, with one JSON value for each message. One goroutine for each worker listens and puts what it hears into a channel.
//@varies The random numbers of Go are others than those of Python, so the words are counted a little differently and the conclusion is the same.
// A small MapReduce with real processes and real files. Two workers die in the middle.
package main

import (
	"encoding/json"
	"fmt"
	"hash/crc32"
	"log"
	"maps"
	"math/rand/v2"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

const (
	reducers = 3
	lease    = time.Second // after this time a silent worker counts as dead
)

// message is a task on the way to a worker, or its answer. The answer with an empty Kind means: give me work.
type message struct {
	Kind     string
	Nr, Maps int
	from     *json.Encoder // the line to the worker who sent it
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// mapTask reads one piece of the text and sorts its words into one file per reducer.
func mapTask(home string, nr int) {
	text, err := os.ReadFile(filepath.Join(home, fmt.Sprintf("in-%d", nr)))
	must(err)
	buckets := make([]map[string]int, reducers)
	for r := range buckets {
		buckets[r] = map[string]int{}
	}
	for word := range strings.FieldsSeq(string(text)) {
		//@ Every worker computes the same reducer for the same word.
		buckets[crc32.ChecksumIEEE([]byte(word))%reducers][word]++ // a combiner: add up at once
	}
	for r, bucket := range buckets {
		save(home, fmt.Sprintf("mid-%d-%d", nr, r), bucket)
	}
}

// reduceTask fetches its own part of every map result, brings equal words together and adds them up.
//@ It gets the same bucket from every map task.
func reduceTask(home string, r, count int) {
	total := map[string]int{}
	for nr := range count {
		for word, n := range load(home, fmt.Sprintf("mid-%d-%d", nr, r)) {
			total[word] += n
		}
	}
	save(home, fmt.Sprintf("out-%d", r), total)
}

func load(home, name string) (counts map[string]int) {
	data, err := os.ReadFile(filepath.Join(home, name))
	must(err)
	must(json.Unmarshal(data, &counts))
	return counts
}

func save(home, name string, counts map[string]int) {
	data, err := json.Marshal(counts)
	must(err)
	part := filepath.Join(home, fmt.Sprintf("%s.%d", name, os.Getpid()))
	must(os.WriteFile(part, data, 0o600))
	//@ The temporary file becomes the real one in a single step.
	must(os.Rename(part, filepath.Join(home, name))) // the finished file appears in one moment
}

func worker(home string, diesAt int) {
	in, out := json.NewDecoder(os.Stdin), json.NewEncoder(os.Stdout)
	for done := 0; ; done++ {
		must(out.Encode(message{}))
		var task message
		if in.Decode(&task) != nil {
			return // the coordinator has closed the line
		}
		if done == diesAt {
			//@ The worker has taken a task and dies.
			os.Exit(1) // took a task and says nothing any more
		}
		if task.Kind == "map" {
			mapTask(home, task.Nr)
		} else {
			reduceTask(home, task.Nr, task.Maps)
		}
		must(out.Encode(task))
	}
}

// start begins a worker process. Everything that it says arrives in the channel.
func start(home string, diesAt int, inbox chan<- message) {
	myself, err := os.Executable()
	must(err)
	cmd := exec.Command(myself, home, strconv.Itoa(diesAt))
	stdin, err := cmd.StdinPipe()
	must(err)
	stdout, err := cmd.StdoutPipe()
	must(err)
	must(cmd.Start())
	go func() {
		in, line := json.NewDecoder(stdout), json.NewEncoder(stdin)
		for {
			m := message{from: line}
			//@ The line is dead. We could act at once, and we wait for the limit, as with a machine that is only silent.
			if in.Decode(&m) != nil {
				return // this worker is gone, its task runs into the time limit
			}
			inbox <- m
		}
	}()
}

func coordinator(home string, count int, deaths map[int]int) (again int) {
	inbox := make(chan message)
	for name := range 4 {
		diesAt, dies := deaths[name]
		if !dies {
			diesAt = -1
		}
		start(home, diesAt, inbox)
	}
	var waiting []*json.Encoder
	//@ The second phase begins only when the first is complete.
	for _, phase := range []struct {
		kind  string
		tasks int
	}{{"map", count}, {"reduce", reducers}} {
		given := map[int]time.Time{} // the zero time = free, not there = done
		for nr := range phase.tasks {
			given[nr] = time.Time{}
		}
		for len(given) > 0 {
			select {
			case m := <-inbox:
				if m.Kind == "" {
					waiting = append(waiting, m.from)
				} else if m.Kind == phase.kind {
					delete(given, m.Nr) // a second answer for the same task does no harm
				}
			case <-time.After(50 * time.Millisecond):
			}
			for nr, since := range given {
				//@ Free are new tasks and those that were given out too long ago.
				if len(waiting) == 0 || time.Since(since) <= lease {
					continue
				}
				if !since.IsZero() {
					again++
				}
				given[nr] = time.Now()
				must(waiting[0].Encode(message{Kind: phase.kind, Nr: nr, Maps: count}))
				waiting = waiting[1:]
			}
		}
	}
	return again // when this program ends, the lines are closed and the workers end too
}

func main() {
	if len(os.Args) == 3 {
		diesAt, err := strconv.Atoi(os.Args[2])
		must(err)
		worker(os.Args[1], diesAt)
		return
	}
	home, err := os.MkdirTemp("", "mr-")
	must(err)
	defer os.RemoveAll(home)
	random := rand.New(rand.NewPCG(7, 7))
	everything := map[string]int{}
	hundred := strings.Fields(strings.Repeat("tea ", 40) + strings.Repeat("rice ", 25) + strings.Repeat("salt ", 12) +
		strings.Repeat("milk ", 10) + strings.Repeat("dal ", 7) + strings.Repeat("ghee ", 4) + strings.Repeat("egg ", 2))
	for nr := range 8 {
		words := make([]string, 20_000)
		for i := range words {
			words[i] = hundred[random.IntN(len(hundred))]
			everything[words[i]]++
		}
		must(os.WriteFile(filepath.Join(home, fmt.Sprintf("in-%d", nr)), []byte(strings.Join(words, " ")), 0o600))
	}
	//@ Which worker dies after how many finished tasks.
	again := coordinator(home, 8, map[int]int{1: 1, 2: 2}) // worker 1 dies at its 2nd task, worker 2 at its 3rd
	result, sum := map[string]int{}, 0
	for r := range reducers {
		part := load(home, fmt.Sprintf("out-%d", r))
		fmt.Printf("out-%d: %v\n", r, part)
		for word, n := range part {
			result[word] = n
			sum += n
		}
	}
	fmt.Println("tasks given out a second time:", again)
	fmt.Println("words:", sum, " same as counting in one program:", maps.Equal(result, everything))
}
