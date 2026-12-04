package calc

import "strings"

func JoinPlus(words []string) string {
	s := ""
	for _, w := range words {
		s += w
	}
	return s
}

func JoinBuilder(words []string) string {
	var sb strings.Builder
	for _, w := range words {
		sb.WriteString(w)
	}
	return sb.String()
}
