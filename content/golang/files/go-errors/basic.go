package main

import (
	"errors"
	"fmt"
	"strconv"
)

var ErrTooYoung = errors.New("too young to vote")

func canVote(ageText string) (bool, error) {
	age, err := strconv.Atoi(ageText)
	if err != nil {
		return false, fmt.Errorf("reading age %q: %w", ageText, err)
	}
	if age < 18 {
		return false, ErrTooYoung
	}
	return true, nil
}

func main() {
	for _, in := range []string{"21", "15", "abc"} {
		ok, err := canVote(in)
		if err != nil {
			fmt.Println("error:", err)
			continue
		}
		fmt.Println(in, "can vote:", ok)
	}
}
