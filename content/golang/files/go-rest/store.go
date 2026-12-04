package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"sync"
)

type Book struct {
	ID    int    `json:"id"`
	Title string `json:"title"`
	Year  int    `json:"year"`
}

var ErrInvalid = errors.New("invalid book")

func (b Book) Validate() error {
	if b.Title == "" {
		return fmt.Errorf("%w: title is required", ErrInvalid)
	}
	if b.Year < 1450 || b.Year > 2026 {
		return fmt.Errorf("%w: year %d is out of range", ErrInvalid, b.Year)
	}
	return nil
}

type Store struct {
	mu     sync.RWMutex
	books  map[int]Book
	nextID int
}

func (s *Store) Create(b Book) Book {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.nextID++
	b.ID = s.nextID
	s.books[b.ID] = b
	return b
}

func main() {
	st := &Store{books: map[int]Book{}}
	for _, body := range []string{
		`{"title": "Go in Action", "year": 2015}`,
		`{"title": "", "year": 2020}`,
		`{"title": "Future", "year": 3000}`,
		`{"title": "Go", "year": }`,
	} {
		var b Book
		if err := json.Unmarshal([]byte(body), &b); err != nil {
			fmt.Println("400 bad JSON")
			continue
		}
		if err := b.Validate(); err != nil {
			fmt.Println("422", err, errors.Is(err, ErrInvalid))
			continue
		}
		saved := st.Create(b)
		out, _ := json.Marshal(saved)
		fmt.Println("201", string(out))
	}
}
