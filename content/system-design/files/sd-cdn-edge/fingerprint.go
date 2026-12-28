// 2.3 CDNs and the edge
// Program "fingerprint" in Go, from the Brainy Bytes System Design subject.
// Run it with go run fingerprint.go.

// A file name that contains a hash of the content. New content, new name.
package main

import (
	"crypto/sha256"
	"fmt"
	"path"
	"strings"
)

func publish(name, content string) string {
	digest := sha256.Sum256([]byte(content))
	ending := path.Ext(name) // with the dot, such as .js
	stem := strings.TrimSuffix(name, ending)
	return fmt.Sprintf("%s.%x%s", stem, digest[:4], ending) // 4 bytes are 8 letters
}

func main() {
	monday := publish("app.js", "show('hello')")
	tuesday := publish("app.js", "show('hello again')")
	wednesday := publish("app.js", "show('hello again')") // released again without a change

	days := [][2]string{{"Monday", monday}, {"Tuesday", tuesday}, {"Wednesday", wednesday}}
	for _, day := range days {
		fmt.Printf("%-10s index.html says <script src=\"/%s\">\n", day[0], day[1])
	}
	fmt.Println("Tuesday needs a new download:", tuesday != monday)
	fmt.Println("Wednesday needs a new download:", wednesday != tuesday)
}
