package calc

import (
	"fmt"
	"net/http"
	"os"
)

func Hello(w http.ResponseWriter, r *http.Request) {
	name := r.URL.Query().Get("name")
	if name == "" {
		name = "Gopher"
	}
	fmt.Fprintf(w, "Hello, %s!", name)
}

func Save(path, text string) error {
	return os.WriteFile(path, []byte(text), 0o644)
}
