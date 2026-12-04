package calc

import (
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"
)

func checkBody(t *testing.T, url, want string) {
	t.Helper()
	rec := httptest.NewRecorder()
	Hello(rec, httptest.NewRequest("GET", url, nil))
	if got := rec.Body.String(); got != want {
		t.Errorf("GET %s = %q, want %q", url, got, want)
	}
}

func TestHello(t *testing.T) {
	t.Parallel()
	checkBody(t, "/", "Hello, Gopher!")
	checkBody(t, "/?name=Asha", "Hello, Asha!")
}

func TestSave(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "note.txt")
	t.Cleanup(func() { t.Log("cleanup runs after the test") })
	if err := Save(path, "hi"); err != nil {
		t.Fatal(err)
	}
	data, _ := os.ReadFile(path)
	if string(data) != "hi" {
		t.Errorf("file has %q", data)
	}
	if t.Context().Err() != nil {
		t.Error("context should still be live")
	}
}
