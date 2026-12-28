// 6.5 Multi-tenancy: many customers on one system
// Program "fair" in Go, from the Brainy Bytes System Design subject.
// Run it with go run fair.go.

// One worker, one big customer and two small ones. Who waits how long?
package main

import (
	"fmt"
	"strings"
)

type Job struct {
	second int
	tenant string
}

type Waits struct {
	tenant  string
	seconds []int
}

func run(todo []Job, fair bool) []*Waits { // the jobs are in the order of time
	lines := map[string][]Job{} // one waiting line for each tenant
	round := []string{}
	waits, of := []*Waits{}, map[string]*Waits{}
	for now := 0; len(todo) > 0 || len(round) > 0; now++ { // each job takes one second
		for len(todo) > 0 && todo[0].second <= now {
			name := "all"
			if fair {
				name = todo[0].tenant
			}
			if len(lines[name]) == 0 {
				round = append(round, name)
			}
			lines[name] = append(lines[name], todo[0])
			todo = todo[1:]
		}
		if len(round) == 0 {
			continue
		}
		name := round[0] // the tenant whose turn it is
		job := lines[name][0]
		lines[name], round = lines[name][1:], round[1:]
		if of[job.tenant] == nil {
			of[job.tenant] = &Waits{tenant: job.tenant}
			waits = append(waits, of[job.tenant])
		}
		of[job.tenant].seconds = append(of[job.tenant].seconds, now-job.second)
		if len(lines[name]) > 0 {
			round = append(round, name) // back to the end of the round
		}
	}
	return waits
}

func main() {
	var jobs []Job
	for range 12 {
		jobs = append(jobs, Job{0, "whale"})
	}
	jobs = append(jobs, Job{1, "asha"}, Job{1, "ben"}, Job{2, "asha"})
	for _, fair := range []bool{false, true} {
		if fair {
			fmt.Println("one line for each")
		} else {
			fmt.Println("one line for all")
		}
		for _, w := range run(jobs, fair) {
			sum := 0
			for _, s := range w.seconds {
				sum += s
			}
			list := strings.Join(strings.Fields(fmt.Sprint(w.seconds)), ", ")
			fmt.Printf("   %-5s waits %s, on average %.1f s\n", w.tenant, list, float64(sum)/float64(len(w.seconds)))
		}
	}
}
