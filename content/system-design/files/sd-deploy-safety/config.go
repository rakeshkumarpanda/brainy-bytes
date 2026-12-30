// 7.3 Changing code and settings safely
// Program "config" in Go, from the Brainy Bytes System Design subject.
// Run it with go run config.go.

// One settings file, four ways to receive it. The program has room for 200 rules, as in a real case of 2025.
package main

import (
	"errors"
	"fmt"
	"strings"
)

const room = 200

// parse is the code that really uses the file. It gives up when the rules do not fit.
func parse(text string) ([]string, error) {
	rules := strings.Fields(text)
	if len(rules) == 0 {
		return nil, errors.New("no rules at all")
	}
	if len(rules) > room {
		return nil, fmt.Errorf("%d rules, room for %d", len(rules), room)
	}
	return rules, nil
}

// otherCheck is a second description of the same file, written by another team.
func otherCheck(text string) bool {
	return len(strings.Fields(text)) <= 1000
}

// realCheck runs the very code that will read the file.
func realCheck(text string) bool {
	_, err := parse(text)
	return err == nil
}

type server struct {
	keepLast, alive bool
	rules           []string
	alarm           error
}

func (s *server) receive(text string) {
	rules, err := parse(text)
	if err != nil {
		s.alarm = err
		s.alive = s.keepLast // without a last good copy the program dies
		return
	}
	s.rules = rules
}

type way struct {
	name  string
	keep  bool
	gate  func(text string) bool // nil means that nobody checks
	steps []int
}

func (w way) publish(text string, fleet []*server) string {
	if w.gate != nil && !w.gate(text) {
		return "refused at the gate"
	}
	done := 0
	for _, size := range w.steps {
		for _, s := range fleet[done:size] {
			s.receive(text)
		}
		done = size
		for _, s := range fleet[:done] {
			if s.alarm != nil {
				return fmt.Sprintf("stopped after %d", done)
			}
		}
	}
	return "sent to all"
}

func main() {
	var rules []string
	for i := range 120 {
		rules = append(rules, fmt.Sprintf("r%d", i))
	}
	good := strings.Join(rules, " ")
	double := good + " " + good // each rule twice, because a query changed
	ways := []way{
		{"no protection       ", false, nil, []int{100}},
		{"other team's check  ", false, otherCheck, []int{100}},
		{"keep the last good  ", true, nil, []int{100}},
		{"steps of 1, 10, 100 ", true, nil, []int{1, 10, 100}},
		{"check with real code", true, realCheck, []int{1, 10, 100}},
	}
	for _, w := range ways {
		var fleet []*server
		for range 100 {
			fleet = append(fleet, &server{keepLast: w.keep, alive: true, rules: []string{"r1"}})
		}
		w.publish(good, fleet)
		what := w.publish(double, fleet)
		alive, alarms := 0, 0
		for _, s := range fleet {
			if s.alive {
				alive++
			}
			if s.alarm != nil {
				alarms++
			}
		}
		fmt.Printf("%s: %-20s alive %3d, saw the bad file %3d\n", w.name, what, alive, alarms)
	}
}
