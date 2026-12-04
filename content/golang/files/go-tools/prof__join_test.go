package shop

import "testing"

func BenchmarkJoinPlus(b *testing.B) {
	for b.Loop() {
		JoinPlus(2000)
	}
}

func BenchmarkJoinBuilder(b *testing.B) {
	for b.Loop() {
		JoinBuilder(2000)
	}
}
