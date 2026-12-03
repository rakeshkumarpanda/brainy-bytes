package main

import (
	"fmt"
	"strings"
)

type List[T any] struct {
	items []T
}

func (l *List[T]) Push(v T) {
	l.items = append(l.items, v)
}

func (l *List[T]) Map[U any](f func(T) U) *List[U] {
	out := &List[U]{}
	for _, v := range l.items {
		out.Push(f(v))
	}
	return out
}

func main() {
	names := &List[string]{}
	names.Push("asha")
	names.Push("ravi")
	lengths := names.Map(func(s string) int { return len(s) })
	upper := names.Map(strings.ToUpper)
	fmt.Println(lengths.items, upper.items)
}
