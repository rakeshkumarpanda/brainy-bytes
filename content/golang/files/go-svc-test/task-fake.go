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

func status(s Store) int {
	if _, err := s.Get(1); err != nil {
		return 500
	}
	return 200
}

func main() {
	// change the second store to failing{}
	fmt.Println(status(mem{1: "Go"}), status(mem{1: "Go"}))
}
