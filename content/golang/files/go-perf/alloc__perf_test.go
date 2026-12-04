package perf

import "testing"

var words = func() []string {
	w := make([]string, 100)
	for i := range w {
		w[i] = "gopher"
	}
	return w
}()

func BenchmarkGrowSlice(b *testing.B) {
	for b.Loop() {
		GrowSlice(1000)
	}
}

func BenchmarkPreSlice(b *testing.B) {
	for b.Loop() {
		PreSlice(1000)
	}
}

func BenchmarkGrowMap(b *testing.B) {
	for b.Loop() {
		GrowMap(1000)
	}
}

func BenchmarkPreMap(b *testing.B) {
	for b.Loop() {
		PreMap(1000)
	}
}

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
