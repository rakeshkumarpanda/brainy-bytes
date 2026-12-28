//@note RawURLEncoding is Base64url without the padding at the end, as tokens need it. hmac.Equal does the work of compare_digest. In a project take the package github.com/golang-jwt/jwt.
//@varies Go writes the JSON without spaces, so the second part of the token is a little shorter.
// A signed token by hand. Anybody can read it, but nobody without the key can change it.
package main

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"log"
	"strings"
)

type Claims struct {
	Iss string `json:"iss"`
	Aud string `json:"aud"`
	Sub string `json:"sub"`
	Exp int    `json:"exp"`
}

var key = []byte("a long random secret that only the server knows")

func b64(data []byte) string { return base64.RawURLEncoding.EncodeToString(data) }

func unb64(text string) []byte {
	data, err := base64.RawURLEncoding.DecodeString(text)
	if err != nil {
		return nil // no JSON and no seal fits this
	}
	return data
}

func seal(text string) string {
	mac := hmac.New(sha256.New, key)
	mac.Write([]byte(text))
	return b64(mac.Sum(nil))
}

func sign(claims Claims) string {
	content, err := json.Marshal(claims)
	if err != nil {
		log.Fatal(err)
	}
	body := b64([]byte(`{"alg":"HS256","typ":"JWT"}`)) + "." + b64(content)
	return body + "." + seal(body)
}

func check(token string, now int, issuer, audience string) string {
	parts := strings.Split(token, ".")
	if len(parts) != 3 {
		return "refused: not a token"
	}
	var head struct{ Alg string }
	if err := json.Unmarshal(unb64(parts[0]), &head); err != nil || head.Alg != "HS256" { // we decide the method, not the token
		return "refused: method"
	}
	if !hmac.Equal([]byte(parts[2]), []byte(seal(parts[0]+"."+parts[1]))) {
		return "refused: seal"
	}
	var c Claims
	if err := json.Unmarshal(unb64(parts[1]), &c); err != nil { // only now do we believe the content
		return "refused: content"
	}
	if c.Iss != issuer || c.Aud != audience {
		return "refused: not from there or not for us"
	}
	if now >= c.Exp {
		return "refused: too old"
	}
	return "welcome " + c.Sub
}

func main() {
	token := sign(Claims{"login.shop", "orders", "asha", 1600})
	parts := strings.Split(token, ".")
	fmt.Println("three parts of", len(parts[0]), len(parts[1]), len(parts[2]), "characters")
	content := string(unb64(parts[1]))
	fmt.Println("anybody can read:", content)

	changed := b64([]byte(strings.Replace(content, "asha", "root", 1)))
	unsigned := b64([]byte(`{"alg":"none"}`)) + "." + changed + "."
	for _, visit := range []struct {
		what, token string
		now         int
		audience    string
	}{
		{"as it is", token, 1000, "orders"},
		{"changed name", parts[0] + "." + changed + "." + parts[2], 1000, "orders"},
		{"without a seal", unsigned, 1000, "orders"},
		{"at another service", token, 1000, "payments"},
		{"later", token, 1700, "orders"},
	} {
		fmt.Printf("%-18s %s\n", visit.what, check(visit.token, visit.now, "login.shop", visit.audience))
	}
}
