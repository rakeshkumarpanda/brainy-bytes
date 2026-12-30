//@note The columns are maps, and data and write lead from a key to a second map, whose keys are the numbers of the oracle. A map in Go has no order, so the changes of a transaction are a slice. The first one of them is the primary.
// Transactions over a plain key value store. No coordinator remembers anything, the cells remember it all.
package main

import "fmt"

type lock struct {
	start   int
	primary string
}

// column leads from a key and a number of the oracle to a value.
type column map[string]map[int]int

func (c column) put(key string, time, value int) {
	if c[key] == nil {
		c[key] = map[int]int{}
	}
	c[key][time] = value
}

// Store has three columns for each key: data (by start time), lock, and write (commit time -> start time).
type Store struct {
	data, write column
	lock        map[string]lock
	clock       int
}

func (s *Store) now() int { // the oracle: every number once, always larger
	s.clock++
	return s.clock
}

func (s *Store) get(key string, at int) int {
	if l, ok := s.lock[key]; ok && l.start <= at {
		s.clean(key, l) // somebody left a lock behind, find out what became of it
	}
	newest := 0
	for commit := range s.write[key] {
		if commit <= at {
			newest = max(newest, commit)
		}
	}
	return s.data[key][s.write[key][newest]]
}

func (s *Store) clean(key string, l lock) {
	for commit, start := range s.write[l.primary] {
		if start == l.start { // the primary was committed: roll forward
			s.write.put(key, commit, start)
			fmt.Printf("   (a reader finishes %s for a dead client)\n", key)
			delete(s.lock, key)
			return
		}
	}
	// not committed: take everything back
	fmt.Printf("   (a reader takes back the lock on %s)\n", key)
	s.unlock(l.primary, l.start)
	delete(s.lock, key)
}

// unlock takes a lock away, but only if it belongs to this transaction.
func (s *Store) unlock(key string, start int) {
	if s.lock[key].start == start {
		delete(s.lock, key)
	}
}

type change struct {
	key   string
	value int
}

type Client struct {
	s     *Store
	start int
}

func (c Client) commit(dies string, changes ...change) string {
	s := c.s
	for _, ch := range changes { // phase 1: lock and write, but nobody sees it
		_, taken := s.lock[ch.key]
		for commit := range s.write[ch.key] {
			if commit > c.start {
				taken = true // somebody else has written a newer value
			}
		}
		if taken {
			for _, u := range changes {
				s.unlock(u.key, c.start)
			}
			return "conflict, try again"
		}
		s.lock[ch.key] = lock{c.start, changes[0].key}
		s.data.put(ch.key, c.start, ch.value)
	}
	if dies == "before" {
		return "client dies before the commit point"
	}
	at := s.now()
	for i, ch := range changes { // phase 2: the first key decides everything
		s.write.put(ch.key, at, c.start)
		delete(s.lock, ch.key)
		if i == 0 && dies == "after" {
			return "client dies right after the commit point"
		}
	}
	return fmt.Sprintf("committed at %d", at)
}

func (s *Store) transfer(amount int, dies string) string {
	t := Client{s, s.now()}
	a, b := s.get("asha", t.start), s.get("bilal", t.start)
	return t.commit(dies, change{"asha", a - amount}, change{"bilal", b + amount})
}

func (s *Store) look() string {
	at := s.now()
	return fmt.Sprintf("asha %d, bilal %d", s.get("asha", at), s.get("bilal", at))
}

func main() {
	s := &Store{data: column{}, write: column{}, lock: map[string]lock{}}
	first := Client{s, s.now()}
	fmt.Println("open accounts:", first.commit("", change{"asha", 100}, change{"bilal", 100}), "|", s.look())
	fmt.Println("transfer 30:  ", s.transfer(30, ""), "|", s.look())
	fmt.Println("transfer 20:  ", s.transfer(20, "before"))
	fmt.Println("  ", s.look())
	fmt.Println("transfer 10:  ", s.transfer(10, "after"))
	fmt.Println("  ", s.look())
	x, y := Client{s, s.now()}, Client{s, s.now()}
	fmt.Println("two at once:  ", x.commit("", change{"asha", 1}), "and", y.commit("", change{"asha", 2}))
}
