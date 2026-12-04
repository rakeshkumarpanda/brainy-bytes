package main

import (
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/hex"
	"fmt"
)

func sign(key []byte, msg string) string {
	m := hmac.New(sha256.New, key)
	m.Write([]byte(msg))
	return hex.EncodeToString(m.Sum(nil))
}

func main() {
	key := []byte("server-side-secret-key")
	sig := sign(key, "user=42&role=reader")
	fmt.Println("signature:", sig[:16], "...")

	ok := hmac.Equal([]byte(sig), []byte(sign(key, "user=42&role=reader")))
	forged := hmac.Equal([]byte(sig), []byte(sign(key, "user=42&role=admin")))
	fmt.Println("genuine:", ok, "forged:", forged)

	fmt.Println(subtle.ConstantTimeCompare([]byte("k3y9"), []byte("k3y9")))

	token := rand.Text()
	fmt.Println("token length:", len(token))
}
