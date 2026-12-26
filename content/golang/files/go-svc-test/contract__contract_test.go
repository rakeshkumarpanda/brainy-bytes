package main

import (
	"errors"
	"testing"
)

// checkStore holds the promises that every BookStore must keep.
func checkStore(t *testing.T, s BookStore) {
	ctx := t.Context()
	b, err := s.Create(ctx, Book{Title: "Learning Go", Year: 2021})
	if err != nil {
		t.Fatal(err)
	}
	if got, err := s.Get(ctx, b.ID); err != nil || got != b {
		t.Errorf("Get after Create: got %+v, %v", got, err)
	}
	if _, err := s.Get(ctx, b.ID+1); !errors.Is(err, ErrNotFound) {
		t.Errorf("unknown id: got %v, want ErrNotFound", err)
	}
	if _, err := s.Create(ctx, Book{Title: "", Year: 2021}); err == nil {
		t.Error("a book without a title was accepted")
	}
}

func TestStores(t *testing.T) {
	t.Run("memory", func(t *testing.T) { checkStore(t, newMemStore()) })
	t.Run("postgres", func(t *testing.T) { checkStore(t, &PGStore{pool: newTestPool(t)}) })
}
