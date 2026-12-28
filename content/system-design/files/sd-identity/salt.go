// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "salt" in Go, from the Brainy Bytes System Design subject.
// Run it with go run salt.go.

// Three users, two of them with the same password. What does somebody see who gets hold of the table?
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"strings"
)

type User struct{ name, password, salt string }

func digest(text string) string {
	hash := sha256.Sum256([]byte(text))
	return hex.EncodeToString(hash[:])[:12] // shortened, so that it fits on the page
}

func main() {
	people := []User{ // salts are random in real life, and much longer
		{"asha", "tea-and-rain-7", "9f31"},
		{"ben", "sunshine", "c07a"},
		{"carl", "sunshine", "51de"},
	}
	ready := map[string]bool{} // computed once, years ago
	for _, common := range []string{"123456", "password", "sunshine"} {
		ready[digest(common)] = true
	}

	fmt.Println("without a salt")
	var open []string
	for _, user := range people {
		hash := digest(user.password)
		fmt.Printf("  %-5s %s\n", user.name, hash)
		if ready[hash] {
			open = append(open, user.name)
		}
	}
	fmt.Printf("  one ready list opens: [%s]\n", strings.Join(open, ", "))

	fmt.Println("with a salt")
	open = nil
	for _, user := range people {
		hash := digest(user.salt + user.password)
		fmt.Printf("  %-5s %s %s\n", user.name, user.salt, hash)
		if ready[hash] {
			open = append(open, user.name)
		}
	}
	fmt.Printf("  the ready list opens: [%s]\n", strings.Join(open, ", "))
	fmt.Println("one letter changed:", digest("sunshine"), "and", digest("sunshinf"))
}
