package perf

import "strings"

func GrowSlice(n int) []int {
	var s []int
	for i := range n {
		s = append(s, i)
	}
	return s
}

func PreSlice(n int) []int {
	s := make([]int, 0, n)
	for i := range n {
		s = append(s, i)
	}
	return s
}

func GrowMap(n int) map[int]int {
	m := map[int]int{}
	for i := range n {
		m[i] = i
	}
	return m
}

func PreMap(n int) map[int]int {
	m := make(map[int]int, n)
	for i := range n {
		m[i] = i
	}
	return m
}

func JoinPlus(words []string) string {
	s := ""
	for _, w := range words {
		s += w + ","
	}
	return s
}

func JoinBuilder(words []string) string {
	var b strings.Builder
	b.Grow(len(words) * 8)
	for _, w := range words {
		b.WriteString(w)
		b.WriteByte(',')
	}
	return b.String()
}
