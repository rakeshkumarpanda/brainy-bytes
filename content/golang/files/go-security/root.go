package main

import (
	"fmt"
	"os"
	"path/filepath"
)

func main() {
	dir, _ := os.MkdirTemp("", "uploads")
	defer os.RemoveAll(dir)
	os.WriteFile(filepath.Join(dir, "cat.png"), []byte("image"), 0o644)

	root, err := os.OpenRoot(dir)
	if err != nil {
		fmt.Println(err)
		return
	}
	defer root.Close()

	for _, name := range []string{"cat.png", "../../etc/passwd", "/etc/passwd"} {
		f, err := root.Open(name)
		if err != nil {
			fmt.Printf("%-18s refused: %v\n", name, err)
			continue
		}
		f.Close()
		fmt.Printf("%-18s opened\n", name)
	}
}
