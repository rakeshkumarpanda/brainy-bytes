// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "passport" in Go, from the Brainy Bytes System Design subject.
// Run it with go run passport.go.

// Who is asking, on whose behalf, and for which service? A small letter that is rewritten at each step.
package main

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"log"
	"slices"
	"strings"
)

type Letter struct {
	From  string   `json:"from"`
	To    string   `json:"to"`
	User  string   `json:"user"`
	Scope []string `json:"scope"`
	Exp   int      `json:"exp"`
}

type Message struct{ body, seal string }

var (
	keys    = map[string]string{"gateway": "g", "orders": "o", "prices": "p"} // one key for each sender, toys here
	callers = map[string][]string{"orders": {"gateway"}, "prices": {"orders"}, "payments": {"orders"}}
)

func seal(sender, body string) string {
	mac := hmac.New(sha256.New, []byte(keys[sender]))
	mac.Write([]byte(body))
	return hex.EncodeToString(mac.Sum(nil))
}

func letter(sender, to, user string, scope []string, now int) Message {
	body, err := json.Marshal(Letter{sender, to, user, scope, now + 60})
	if err != nil {
		log.Fatal(err)
	}
	return Message{string(body), seal(sender, string(body))}
}

func accept(me, needs string, message Message, now int) string {
	var c Letter
	if err := json.Unmarshal([]byte(message.body), &c); err != nil {
		return "refused: not a letter"
	}
	switch {
	case !hmac.Equal([]byte(message.seal), []byte(seal(c.From, message.body))):
		return "refused: seal"
	case c.To != me:
		return "refused: written to " + c.To
	case !slices.Contains(callers[me], c.From):
		return "refused: " + c.From + " may not call " + me
	case now >= c.Exp:
		return "refused: too old"
	case !slices.Contains(c.Scope, needs):
		return "refused: no right for " + needs
	}
	return "ok, " + c.From + " asks for " + c.User
}

func main() {
	first := letter("gateway", "orders", "asha", []string{"orders.read", "pay"}, 0)
	fmt.Println("orders:              ", accept("orders", "orders.read", first, 1))
	second := letter("orders", "payments", "asha", []string{"pay"}, 1) // a new letter with fewer rights
	fmt.Println("payments:            ", accept("payments", "pay", second, 2))
	fmt.Println("the first one reused:", accept("payments", "pay", first, 2))
	fmt.Println("prices tries to pay: ", accept("payments", "pay", letter("prices", "payments", "asha", []string{"pay"}, 2), 3))
	fmt.Println("a changed name:      ", accept("payments", "pay", Message{strings.Replace(second.body, "asha", "ben", 1), second.seal}, 3))
	fmt.Println("two minutes later:   ", accept("payments", "pay", second, 121))
}
