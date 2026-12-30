// 4.5 Isolation anomalies and distributed transactions
// Program "spanner" in Go, from the Brainy Bytes System Design subject.
// Run it with go run spanner.go.

// Two shards, stamps from honest clocks, and a reader who wants one moment everywhere.
package main

import "fmt"

const errorMs = 4 // each clock may be wrong by this much

type version struct{ stamp, value int }

type shard struct {
	versions []version
	prepared *version
	last     int // the latest stamp that this shard has given out
}

// prepare promises, and names a stamp that is later than everything this shard has given out.
func (s *shard) prepare(now, value int) int {
	s.last = max(s.last, now) + 1
	s.prepared = &version{s.last, value}
	return s.last
}

func (s *shard) commit(stamp int) {
	s.versions = append(s.versions, version{stamp, s.prepared.value})
	s.prepared = nil
	s.last = max(s.last, stamp)
}

func (s *shard) read(at int) (value int, ok bool) {
	if s.prepared != nil && s.prepared.stamp <= at {
		return 0, false // something may still get a stamp before this moment
	}
	for _, v := range s.versions {
		if v.stamp <= at {
			value = v.value
		}
	}
	return value, true
}

// answer is what a reader hears: the value, or nil if he has to wait.
func (s *shard) answer(at int) any {
	if value, ok := s.read(at); ok {
		return value
	}
	return nil
}

func main() {
	delhi, london := &shard{versions: []version{{0, 100}}}, &shard{versions: []version{{0, 100}}}
	now := 1000 // the true time in ms, nobody knows this number exactly
	p1, p2 := delhi.prepare(now+2, 70), london.prepare(now-3, 130)
	fmt.Println("proposed stamps: delhi", p1, " london", p2)
	latest := now + 3 + errorMs // the coordinator's clock is 3 ms ahead, plus the error
	stamp := max(p1, p2, latest)
	fmt.Println("commit stamp:", stamp)
	fmt.Println("a reader asks for the moment 1005 now:", delhi.answer(1005), london.answer(1005), "(both must wait)")
	for now+3-errorMs <= stamp { // commit wait
		now++
	}
	fmt.Println("answer to the client at true time", now, "after waiting", now-1000, "ms")
	delhi.commit(stamp)
	london.commit(stamp)
	for _, at := range []int{999, 1006, 1007, 1020} {
		a, _ := delhi.read(at)
		b, _ := london.read(at)
		fmt.Printf("read at %d: delhi %3d  london %3d  sum %d\n", at, a, b, a+b)
	}
}
