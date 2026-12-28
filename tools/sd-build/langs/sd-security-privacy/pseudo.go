// Is a hashed phone number still a phone number? And what does a secret key change?
package main

import (
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"regexp"
	"time"
)

//@ A plain hash. Everybody can compute it.
func plainHash(phone string) string {
	hash := sha256.Sum256([]byte(phone))
	return hex.EncodeToString(hash[:8])
}

var key = make([]byte, 32) // kept in the key service, not beside the data

//@ The key makes the difference. It must not lie in the same database.
func token(phone, purpose string) string {
	mac := hmac.New(sha256.New, key)
	//@ The purpose goes in as well, so each use gets its own tokens.
	mac.Write([]byte(purpose + ":" + phone))
	return hex.EncodeToString(mac.Sum(nil)[:8])
}

// search tries all possible endings of the number until the hash is the wanted one.
func search(wanted string) (phone string, found bool) {
	//@ All 100,000 possible endings are tried.
	for i := range 100_000 {
		phone := fmt.Sprintf("+91 98765 %05d", i)
		if plainHash(phone) == wanted {
			return phone, true
		}
	}
	return "", false
}

//@ Simple patterns for the log.
var rules = []struct {
	pattern *regexp.Regexp
	name    string
}{
	{regexp.MustCompile(`[\w.+-]+@[\w-]+\.[\w.]+`), "<email>"},
	{regexp.MustCompile(`\+\d[\d ]{8,}\d`), "<phone>"},
}

func clean(line string) string {
	for _, r := range rules {
		line = r.pattern.ReplaceAllString(line, r.name)
	}
	return line
}

func main() {
	rand.Read(key)
	customer := "+91 98765 43210"
	start := time.Now()
	phone, _ := search(plainHash(customer))
	fmt.Println("plain hash, last five digits unknown: found again:", phone == customer, "| under one second:", time.Since(start) < time.Second)
	//@ The same search against a token with a key.
	_, found := search(token(customer, "stats"))
	fmt.Println("with a secret key, the same search finds it:", found)
	fmt.Println("same person, same purpose, same token:", token(customer, "stats") == token(customer, "stats"))
	fmt.Println("same person, two purposes, same token:", token(customer, "stats") == token(customer, "support"))

	lines := []string{"order 17 paid by asha@mail.example", "call +91 98765 43210 about order 17", "note: Asha lives above the bakery"}
	for _, line := range lines {
		fmt.Println("log:", clean(line))
	}
}
