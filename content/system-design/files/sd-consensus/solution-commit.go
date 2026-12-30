// 4.4 Consensus, leases and coordination
// Assignment: Vote and commit, the two rules of Raft. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-commit.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func lastTerm(log []int) int {
	if len(log) == 0 {
		return 0
	}
	return log[len(log)-1]
}

func mayVote(voter, candidate []int) bool {
	if lastTerm(voter) != lastTerm(candidate) {
		return lastTerm(candidate) > lastTerm(voter)
	}
	return len(candidate) >= len(voter)
}

func commit(leader, stored []int, term int) int {
	need := len(stored)/2 + 1
	for position := len(leader); position > 0; position-- {
		copies := 0
		for _, s := range stored {
			if s >= position {
				copies++
			}
		}
		if copies >= need && leader[position-1] == term {
			return position
		}
	}
	return 0
}

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("mayVote([]int{1, 1, 2}, []int{1, 1, 1, 1})", "false", func() any {
		return mayVote([]int{1, 1, 2}, []int{1, 1, 1, 1})
	})
	bbCheck("mayVote([]int{1, 1, 2}, []int{1, 1, 2})", "true", func() any {
		return mayVote([]int{1, 1, 2}, []int{1, 1, 2})
	})
	bbCheck("mayVote([]int{}, []int{})", "true", func() any {
		return mayVote([]int{}, []int{})
	})
	bbCheck("commit([]int{1, 1, 2, 2}, []int{4, 3, 3, 1, 1}, 2)", "3", func() any {
		return commit([]int{1, 1, 2, 2}, []int{4, 3, 3, 1, 1}, 2)
	})
	bbCheck("commit([]int{1, 2}, []int{2, 2, 2, 1, 1}, 3)", "0", func() any {
		return commit([]int{1, 2}, []int{2, 2, 2, 1, 1}, 3)
	})
	bbCheck("commit([]int{1, 2, 3}, []int{3, 3, 3, 1, 1}, 3)", "3", func() any {
		return commit([]int{1, 2, 3}, []int{3, 3, 3, 1, 1}, 3)
	})
	bbCheck("commit([]int{1, 1}, []int{2, 2, 1, 1}, 1)", "1", func() any {
		return commit([]int{1, 1}, []int{2, 2, 1, 1}, 1)
	})
}
