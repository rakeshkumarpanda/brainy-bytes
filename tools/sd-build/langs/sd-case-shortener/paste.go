//@note Two maps stand for the two stores. The function maps.DeleteFunc takes everything out of a map that fits a condition, so the cleaner is short.
// A tiny pastebin. The text lies under the hash of its content, and the small row holds the rest.
package main

import (
	"crypto/sha256"
	"fmt"
	"maps"
)

type row struct {
	text  string
	until int // 0 means that the paste stays
}

func (r row) expired(now int) bool { return r.until != 0 && now >= r.until }

var (
	texts = map[string]string{} // stands for the object store
	rows  = map[string]row{}    // stands for the database
)

// save keeps a text. With 0 days it stays for ever.
func save(code, text string, now, days int) string {
	hash := sha256.Sum256([]byte(text))
	name := fmt.Sprintf("%x", hash[:6]) // six bytes are twelve characters
	_, known := texts[name]
	texts[name] = text // the same text twice is stored once
	until := 0
	if days > 0 {
		until = now + days
	}
	rows[code] = row{name, until}
	if known {
		return "known already"
	}
	return "stored"
}

func read(code string, now int) string {
	r, ok := rows[code]
	if !ok {
		return "404 never existed"
	}
	if r.expired(now) {
		return "410 has expired"
	}
	return "200 " + texts[r.text]
}

func clean(now int) {
	maps.DeleteFunc(rows, func(_ string, r row) bool { return r.expired(now) })
	used := map[string]bool{}
	for _, r := range rows {
		used[r.text] = true
	}
	maps.DeleteFunc(texts, func(name, _ string) bool { return !used[name] })
}

func main() {
	fmt.Println("aB3:", save("aB3", "print('hello')", 0, 1))
	fmt.Println("kP9:", save("kP9", "print('hello')", 0, 0))
	fmt.Println("day 0:", read("aB3", 0), "|", read("kP9", 0), "| texts:", len(texts))
	fmt.Println("day 1:", read("aB3", 1), "| rows:", len(rows))
	clean(1)
	fmt.Println("after cleaning:", read("aB3", 1), "|", read("kP9", 1), "| rows:", len(rows), "texts:", len(texts))
}
