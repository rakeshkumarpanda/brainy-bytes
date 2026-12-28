// 7.6 Containers and Kubernetes from zero
// Program "cache" in Go, from the Brainy Bytes System Design subject.
// Run it with go run cache.go.

// The name of a layer is a fingerprint of the instruction, of the files it uses and of everything below it.
package main

import (
	"crypto/sha256"
	"fmt"
)

type step struct {
	text string
	uses []string
}

type layer struct{ text, name, how string }

func build(steps []step, files map[string]string, cache map[string]bool) []layer {
	below := ""
	var report []layer
	for _, s := range steps {
		content := ""
		for _, f := range s.uses {
			content += files[f]
		}
		name := fmt.Sprintf("%x", sha256.Sum256([]byte(below+s.text+content)))[:8]
		how := "built"
		if cache[name] {
			how = "cache"
		}
		report = append(report, layer{s.text, name, how})
		cache[name] = true
		below = name
	}
	return report
}

func main() {
	files := map[string]string{"requirements.txt": "flask", "shop.py": "print('tea')"}
	steps := []step{
		{"FROM python:3.13-slim", nil},
		{"COPY requirements.txt .", []string{"requirements.txt"}},
		{"RUN pip install -r requirements.txt", nil},
		{"COPY . .", []string{"requirements.txt", "shop.py"}},
	}
	cache := map[string]bool{}
	for _, change := range []string{"first build", "new line in shop.py", "new library"} {
		switch change {
		case "new line in shop.py":
			files["shop.py"] = "print('coffee')"
		case "new library":
			files["requirements.txt"] = "flask redis"
		}
		fmt.Println(change)
		for _, l := range build(steps, files, cache) {
			fmt.Printf("  %s  %s  %s\n", l.name, l.how, l.text)
		}
	}
}
