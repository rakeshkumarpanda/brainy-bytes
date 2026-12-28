package main

import (
	"encoding/base64"
	"fmt"
	"strings"

	"github.com/golang-jwt/jwt/v5"
)

func main() {
	key := []byte("dev-only-secret-not-for-production-1234")
	tok, _ := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{"sub": "ravi", "role": "user"}).SignedString(key)
	parts := strings.Split(tok, ".")
	fmt.Println("the token has", len(parts), "parts")

	// anybody can read it, no key is needed
	head, _ := base64.RawURLEncoding.DecodeString(parts[0])
	body, _ := base64.RawURLEncoding.DecodeString(parts[1])
	fmt.Println("header:", string(head))
	fmt.Println("claims:", string(body))

	// change one word and keep the old signature
	forged := strings.Replace(string(body), "user", "admin", 1)
	parts[1] = base64.RawURLEncoding.EncodeToString([]byte(forged))
	fmt.Println("changed to:", forged)

	give := func(*jwt.Token) (any, error) { return key, nil }
	for _, t := range []string{tok, strings.Join(parts, ".")} {
		_, err := jwt.Parse(t, give, jwt.WithValidMethods([]string{"HS256"}))
		fmt.Println("check:", err)
	}
}
