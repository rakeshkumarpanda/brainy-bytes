package main

import (
	"fmt"
	"iter"
)

type Playlist struct {
	songs []string
}

func (p *Playlist) All() iter.Seq2[int, string] {
	return func(yield func(int, string) bool) {
		for i, s := range p.songs {
			if !yield(i+1, s) {
				return
			}
		}
	}
}

func Evens() iter.Seq[int] {
	return func(yield func(int) bool) {
		for n := 0; ; n += 2 {
			if !yield(n) {
				return
			}
		}
	}
}

func Filter[T any](seq iter.Seq[T], keep func(T) bool) iter.Seq[T] {
	return func(yield func(T) bool) {
		for v := range seq {
			if keep(v) && !yield(v) {
				return
			}
		}
	}
}

func main() {
	p := &Playlist{songs: []string{"Song A", "Song B"}}
	for n, s := range p.All() {
		fmt.Println(n, s)
	}

	count := 0
	for v := range Filter(Evens(), func(n int) bool { return n%3 == 0 }) {
		fmt.Print(v, " ")
		count++
		if count == 4 {
			break
		}
	}
	fmt.Println()
}
