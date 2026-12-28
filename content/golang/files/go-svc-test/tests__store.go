package main

import (
	"context"
	"errors"
	"sync"
)

type Book struct {
	ID    int64  `json:"id"`
	Title string `json:"title"`
	Year  int    `json:"year"`
}

var ErrNotFound = errors.New("book not found")

// BookStore is all the handlers know about storage. Tests plug in a fake, main plugs in Postgres.
type BookStore interface {
	Create(ctx context.Context, b Book) (Book, error)
	Get(ctx context.Context, id int64) (Book, error)
}

// memStore is a fake: a map behind a mutex. Good for handler tests.
type memStore struct {
	mu    sync.Mutex
	books map[int64]Book
	next  int64
}

func newMemStore() *memStore { return &memStore{books: map[int64]Book{}} }

func (m *memStore) Create(_ context.Context, b Book) (Book, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	if b.Title == "" || b.Year < 1450 || b.Year > 2026 {
		return Book{}, errors.New("the book breaks a rule of the table")
	}
	m.next++
	b.ID = m.next
	m.books[b.ID] = b
	return b, nil
}

func (m *memStore) Get(_ context.Context, id int64) (Book, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	b, ok := m.books[id]
	if !ok {
		return Book{}, ErrNotFound
	}
	return b, nil
}
