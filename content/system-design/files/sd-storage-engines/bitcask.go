// 3.3 Logs, LSM trees and B-trees
// Program "bitcask" in Go, from the Brainy Bytes System Design subject.
// Run it with go run bitcask.go.

// A key and value store in 40 lines: a log that only grows and a table of places in memory.
package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"log"
	"slices"
	"strings"
)

type Store struct {
	log   []byte         // stands for the file on the disk
	place map[string]int // key -> where its newest record begins
}

func NewStore(old []byte) *Store {
	s := &Store{log: slices.Clone(old), place: map[string]int{}}
	for at := 0; at < len(s.log); { // after a restart: read the whole log once
		key, value, after := s.readRecord(at)
		s.remember(key, value, at)
		at = after
	}
	return s
}

func (s *Store) readRecord(at int) (key, value string, after int) {
	end := at + bytes.IndexByte(s.log[at:], '\n')
	key, value, _ = strings.Cut(string(s.log[at:end]), "=")
	return key, value, end + 1
}

func (s *Store) remember(key, value string, at int) {
	if value == "" { // an empty value is our tombstone
		delete(s.place, key)
	} else {
		s.place[key] = at
	}
}

func (s *Store) Set(key, value string) {
	at := len(s.log)
	s.log = append(s.log, key+"="+value+"\n"...) // always at the end, never in the middle
	s.remember(key, value, at)
}

func (s *Store) Delete(key string) { s.Set(key, "") }

func (s *Store) Get(key string) string {
	at, ok := s.place[key]
	if !ok {
		return "nil"
	}
	_, value, _ := s.readRecord(at)
	return value
}

// places writes the table as text. JSON sorts the keys of a map.
func (s *Store) places() string {
	text, err := json.Marshal(s.place)
	if err != nil {
		log.Fatal(err)
	}
	return string(text)
}

func (s *Store) Merge() *Store {
	var keys []string
	for key := range s.place {
		keys = append(keys, key)
	}
	slices.Sort(keys)
	fresh := NewStore(nil)
	for _, key := range keys {
		fresh.Set(key, s.Get(key))
	}
	return fresh
}

func main() {
	s := NewStore(nil)
	s.Set("asha", "Pune")
	s.Set("bilal", "Delhi")
	s.Set("asha", "Mumbai")
	s.Delete("bilal")
	s.Set("chen", "Goa")
	fmt.Println(string(s.log))
	fmt.Println("places:", s.places())
	fmt.Println("asha:", s.Get("asha"), " bilal:", s.Get("bilal"))

	again := NewStore(s.log) // the program was stopped and starts again
	fmt.Println("after a restart:", again.places() == s.places())
	small := s.Merge()
	fmt.Printf("merged from %d to %d bytes: [%s]\n", len(s.log), len(small.log), strings.Join(strings.Fields(string(small.log)), ", "))
}
