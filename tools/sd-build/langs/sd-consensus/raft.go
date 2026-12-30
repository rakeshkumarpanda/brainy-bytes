//@note The method timeout is called startElection here. A vote is the number of a server, and 0 stands for nobody, which is the zero value of an int in Go.
//@varies The storms use the random numbers of Go and not those of Python, so the number in the last line is another one. The first six lines and the 0 are the same.
// Raft on one page: votes, copying the log, and a test that breaks everything it can.
package main

import (
	"fmt"
	"math/rand/v2"
	"slices"
	"strings"
)

type entry struct{ term, value int }

type server struct {
	name       int
	up, leader bool
	term       int
	vote       int // the number of a server, or 0 for nobody
	log        []entry
	commit     int // so many entries are confirmed
}

func (s *server) lastTerm() int {
	if len(s.log) == 0 {
		return 0
	}
	return s.log[len(s.log)-1].term
}

// asNew says whether the log of s is at least as new as the one of other. The term counts first, and then the length.
func (s *server) asNew(other *server) bool {
	if s.lastTerm() != other.lastTerm() {
		return s.lastTerm() > other.lastTerm()
	}
	return len(s.log) >= len(other.log)
}

type cluster struct {
	servers []*server
	careful bool
	side    [5]int // servers with the same number can talk to each other
	told    []int
}

func newCluster(careful bool) *cluster {
	c := &cluster{careful: careful}
	for name := 1; name <= 5; name++ {
		c.servers = append(c.servers, &server{name: name, up: true})
	}
	return c
}

// reach returns the servers that a can talk to, a itself included.
func (c *cluster) reach(a *server) []*server {
	var found []*server
	for _, b := range c.servers {
		if a.up && b.up && c.side[a.name-1] == c.side[b.name-1] {
			found = append(found, b)
		}
	}
	return found
}

func (c *cluster) startElection(n int) {
	candidate := c.servers[n-1]
	if !candidate.up || candidate.leader {
		return
	}
	candidate.term++
	candidate.vote = n
	votes := 0
	for _, v := range c.reach(candidate) {
		if v.term > candidate.term { // somebody is further ahead: give up
			candidate.term, candidate.vote = v.term, 0
			return
		}
		if v.term < candidate.term {
			v.term, v.vote, v.leader = candidate.term, 0, false
		}
		if (v.vote == 0 || v.vote == n) && (candidate.asNew(v) || !c.careful) {
			v.vote = n
			votes++
		}
	}
	if votes >= 3 {
		candidate.leader = true
		c.copy(candidate)
	}
}

// copy sends the log of the leader. A follower keeps the common part and takes over the rest.
func (c *cluster) copy(l *server) {
	var have []*server
	for _, f := range c.reach(l) {
		if f.term > l.term {
			l.term, l.vote, l.leader = f.term, 0, false
			return
		}
		if f != l {
			f.term, f.leader = l.term, false
			same := 0
			for same < min(len(f.log), len(l.log)) && f.log[same] == l.log[same] {
				same++
			}
			if same < len(l.log) {
				f.log = slices.Concat(f.log[:same], l.log[same:])
			}
		}
		have = append(have, f)
	}
	if len(have) >= 3 && len(l.log) > 0 && l.lastTerm() == l.term {
		for _, e := range l.log[l.commit:] {
			c.told = append(c.told, e.value) // only now the client hears ok
		}
		for _, f := range have {
			f.commit = len(l.log)
		}
	}
}

// set lets a client write a value, at the newest leader or at a certain one. 0 means any leader.
func (c *cluster) set(value, at int) {
	var l *server
	for _, s := range c.servers {
		if s.leader && s.up && (at == 0 || at == s.name) && (l == nil || s.term > l.term) {
			l = s
		}
	}
	if l != nil {
		l.log = append(l.log, entry{l.term, value})
		c.copy(l)
	}
}

// broken looks for a position at which two servers have carried out different values.
func (c *cluster) broken() bool {
	for _, a := range c.servers {
		for _, b := range c.servers {
			for i := range min(a.commit, b.commit, len(a.log), len(b.log)) {
				if a.log[i] != b.log[i] {
					return true
				}
			}
		}
	}
	return false
}

func (c *cluster) show(text string) {
	var logs []string
	for _, s := range c.servers {
		star, values := " ", ""
		if s.leader {
			star = "*"
		}
		for _, e := range s.log {
			values += fmt.Sprint(e.value)
		}
		logs = append(logs, fmt.Sprintf("S%d%s%-4s", s.name, star, values))
	}
	fmt.Printf("%-28s %s   told: %v\n", text, strings.Join(logs, "  "), strings.Join(strings.Fields(fmt.Sprint(c.told)), ", "))
}

func storm(seed uint64, careful bool) bool {
	rnd, c := rand.New(rand.NewPCG(seed, seed)), newCluster(careful)
	for step := range 60 {
		what, n := rnd.Float64(), 1+rnd.IntN(5)
		s := c.servers[n-1]
		switch {
		case what < 0.35:
			c.set(step, 0)
		case what < 0.6:
			c.startElection(n)
		case what < 0.75:
			for i := range c.side {
				c.side[i] = rnd.IntN(2)
			}
		case what < 0.85:
			s.up, s.leader = false, false
		default:
			s.up = true
		}
		if c.broken() {
			return true
		}
	}
	return false
}

func main() {
	c := newCluster(true)
	c.startElection(1)
	c.show("server 1 is elected")
	c.set(5, 0)
	c.show("a client writes 5")
	c.side = [5]int{1, 1, 0, 0, 0}
	c.set(7, 1)
	c.show("cut 1 2 | 3 4 5, write 7")
	c.startElection(3)
	c.show("server 3 is elected")
	c.set(8, 3)
	c.show("a client writes 8")
	c.side = [5]int{}
	c.copy(c.servers[2])
	c.show("the line is back")

	fmt.Println()
	for _, careful := range []bool{true, false} {
		bad := 0
		for seed := range 2000 {
			if storm(uint64(seed), careful) {
				bad++
			}
		}
		name := "voters do not look: "
		if careful {
			name = "voters compare logs:"
		}
		fmt.Println(name, bad, "of 2000 storms ended with two truths")
	}
}
