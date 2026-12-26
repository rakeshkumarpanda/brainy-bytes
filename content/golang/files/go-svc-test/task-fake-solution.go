package main

import (
	"errors"
	"fmt"
)

type Store interface{ Get(id int) (string, error) }

type mem map[int]string

func (m mem) Get(id int) (string, error) {
	v, ok := m[id]
	if !ok {
		return "", errors.New("missing")
	}
	return v, nil
}

type failing struct{}

func (failing) Get(int) (string, error) { return "", errors.New("disk full") }

func status(s Store) int {
	if _, err := s.Get(1); err != nil {
		return 500
	}
	return 200
}

func main() {
	fmt.Println(status(mem{1: "Go"}), status(failing{}))
}
