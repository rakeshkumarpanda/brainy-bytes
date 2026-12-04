package shop

import "strings"

func JoinPlus(n int) string {
	s := ""
	for range n {
		s += "x"
	}
	return s
}

func JoinBuilder(n int) string {
	var sb strings.Builder
	for range n {
		sb.WriteString("x")
	}
	return sb.String()
}
