// 7.8 Security and privacy architecture
// Program "pseudo" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run pseudo.go.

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

func plainHash(phone string) string {
	hash := sha256.Sum256([]byte(phone))
	return hex.EncodeToString(hash[:8])
}

var key = make([]byte, 32) // kept in the key service, not beside the data

func token(phone, purpose string) string {
	mac := hmac.New(sha256.New, key)
	mac.Write([]byte(purpose + ":" + phone))
	return hex.EncodeToString(mac.Sum(nil)[:8])
}

// search tries all possible endings of the number until the hash is the wanted one.
func search(wanted string) (phone string, found bool) {
	for i := range 100_000 {
		phone := fmt.Sprintf("+91 98765 %05d", i)
		if plainHash(phone) == wanted {
			return phone, true
		}
	}
	return "", false
}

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
	_, found := search(token(customer, "stats"))
	fmt.Println("with a secret key, the same search finds it:", found)
	fmt.Println("same person, same purpose, same token:", token(customer, "stats") == token(customer, "stats"))
	fmt.Println("same person, two purposes, same token:", token(customer, "stats") == token(customer, "support"))

	lines := []string{"order 17 paid by asha@mail.example", "call +91 98765 43210 about order 17", "note: Asha lives above the bakery"}
	for _, line := range lines {
		fmt.Println("log:", clean(line))
	}
}
