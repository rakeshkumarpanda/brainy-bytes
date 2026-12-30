//@note Go has no arguments with a default value, so the conditions are a small struct, and an empty text means no condition. The lesson speaks of both_edit(True), which is bothEdit(true) here.
// Two people edit the same object. Without a condition the later one silently wins.
package main

import (
	"crypto/md5"
	"fmt"
)

const (
	ok                 = 200
	preconditionFailed = 412
)

type Condition struct{ IfMatch, IfNoneMatch string }

type Store struct{ data map[string]string }

func NewStore() *Store {
	return &Store{data: map[string]string{}}
}

// Get returns the content and its tag.
func (s *Store) Get(key string) (string, string) {
	body := s.data[key]
	return body, fmt.Sprintf("%x", md5.Sum([]byte(body)))[:6]
}

func (s *Store) Put(key, body string, when Condition) int {
	if _, there := s.data[key]; there && when.IfNoneMatch == "*" {
		return preconditionFailed
	}
	if _, tag := s.Get(key); when.IfMatch != "" && tag != when.IfMatch {
		return preconditionFailed // somebody was faster
	}
	s.data[key] = body
	return ok
}

func bothEdit(careful bool) {
	store := NewStore()
	store.Put("list", "milk", Condition{})
	asha, tagA := store.Get("list")
	ben, tagB := store.Get("list")
	if !careful {
		tagA, tagB = "", ""
	}
	first := store.Put("list", asha+", eggs", Condition{IfMatch: tagA})
	second := store.Put("list", ben+", rice", Condition{IfMatch: tagB})
	fmt.Println("  Asha", first, " Ben", second)
	for second == preconditionFailed { // read again, change again, try again
		ben, tagB = store.Get("list")
		second = store.Put("list", ben+", rice", Condition{IfMatch: tagB})
		fmt.Println("  Ben tries again:", second)
	}
	list, _ := store.Get("list")
	fmt.Println("  the list:", list)
}

func main() {
	fmt.Println("no condition")
	bothEdit(false)
	fmt.Println("only if nobody changed it")
	bothEdit(true)
	s := NewStore()
	ifNew := Condition{IfNoneMatch: "*"}
	fmt.Println("create if new:", s.Put("job-7.lock", "worker 1", ifNew), s.Put("job-7.lock", "worker 2", ifNew))
}
