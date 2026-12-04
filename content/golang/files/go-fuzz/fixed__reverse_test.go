package text

import (
	"testing"
	"unicode/utf8"
)

func FuzzReverse(f *testing.F) {
	for _, seed := range []string{"Hello", " ", "!12345", "नमस्ते"} {
		f.Add(seed)
	}
	f.Fuzz(func(t *testing.T, orig string) {
		rev, err := Reverse(orig)
		if err != nil {
			return
		}
		back, _ := Reverse(rev)
		if orig != back {
			t.Errorf("before: %q, after: %q", orig, back)
		}
		if !utf8.ValidString(rev) {
			t.Errorf("Reverse produced invalid UTF-8 %q", rev)
		}
	})
}
