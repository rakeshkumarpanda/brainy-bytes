package calc

import (
	"fmt"
	"testing"
)

var words = []string{"go", "is", "fast", "and", "simple", "to", "learn", "for", "everyone", "today"}

func BenchmarkJoinPlus(b *testing.B) {
	for b.Loop() {
		JoinPlus(words)
	}
}

func BenchmarkJoinBuilder(b *testing.B) {
	for b.Loop() {
		JoinBuilder(words)
	}
}

func ExampleJoinBuilder() {
	fmt.Println(JoinBuilder([]string{"Go", "pher"}))
	// Output: Gopher
}
