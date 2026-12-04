package calc

import "testing"

func TestAdd(t *testing.T) {
	got := Add(2, 2)
	if got != 4 {
		t.Errorf("Add(2, 2) = %d, want 4", got)
	}
}

func TestAbs(t *testing.T) {
	if got := Abs(-3); got != 3 {
		t.Fatalf("Abs(-3) = %d, want 3", got)
	}
}
