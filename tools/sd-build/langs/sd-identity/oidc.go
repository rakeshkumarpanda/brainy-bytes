//@note The keys and signatures come from the standard library. A struct can be the key of a map, so issuer and number of the person stay two fields. In a project take the package github.com/coreos/go-oidc.
// OpenID Connect: the login server signs an ID token, and the shop checks every part of it before it believes a word.
package main

import (
	"crypto"
	"crypto/rand"
	"crypto/rsa"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"log"
	"strings"
)

const issuer, client, now = "https://login.example", "tea-shop", 1_000_000

type Head struct {
	Alg string `json:"alg"`
	Kid string `json:"kid"`
}

type Claims struct {
	Iss           string `json:"iss"`
	Aud           string `json:"aud"`
	Sub           string `json:"sub"`
	Email         string `json:"email"`
	EmailVerified bool   `json:"email_verified"`
	Iat           int    `json:"iat"`
	Exp           int    `json:"exp"`
	Nonce         string `json:"nonce"`
}

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

var b64 = base64.RawURLEncoding

func read(part string, into any) error {
	data, err := b64.DecodeString(part)
	if err != nil {
		return err
	}
	return json.Unmarshal(data, into)
}

type LoginServer struct {
	keys    map[string]*rsa.PrivateKey
	current string
}

func newLoginServer() *LoginServer {
	l := &LoginServer{keys: map[string]*rsa.PrivateKey{}}
	l.rotate("2026-11")
	return l
}

func (l *LoginServer) rotate(kid string) {
	l.keys[kid], l.current = must(rsa.GenerateKey(rand.Reader, 2048)), kid
}

//@ Public keys at a public address. In real life this is a JSON document.
func (l *LoginServer) jwks() map[string]*rsa.PublicKey { // a public address, everybody may read it
	public := map[string]*rsa.PublicKey{}
	for kid, key := range l.keys {
		public[kid] = &key.PublicKey
	}
	return public
}

func (l *LoginServer) idToken(nonce string, changes ...func(*Claims)) string {
	claims := Claims{issuer, client, "u-81723", "asha@mail.example", true, now, now + 300, nonce}
	for _, change := range changes {
		change(&claims)
	}
	body := b64.EncodeToString(must(json.Marshal(Head{"RS256", l.current}))) + "." + b64.EncodeToString(must(json.Marshal(claims)))
	hash := sha256.Sum256([]byte(body))
	return body + "." + b64.EncodeToString(must(rsa.SignPKCS1v15(rand.Reader, l.keys[l.current], crypto.SHA256, hash[:])))
}

type Person struct{ issuer, subject string }

type Shop struct {
	login    *LoginServer
	known    map[string]*rsa.PublicKey
	fetched  int
	accounts map[Person]int
}

func (s *Shop) key(kid string) *rsa.PublicKey {
	//@ This is how a change of keys arrives at the shop without anybody typing anything.
	if s.known[kid] == nil { // an unknown key: look once at the address of the issuer
		s.known = s.login.jwks()
		s.fetched++
	}
	return s.known[kid]
}

func (s *Shop) enter(token, nonce string) string {
	parts := strings.Split(token, ".")
	if len(parts) != 3 {
		return "refused: not a token"
	}
	var head Head
	var payload Claims
	if read(parts[0], &head) != nil || read(parts[1], &payload) != nil {
		return "refused: not a token"
	}
	key := s.key(head.Kid)
	if head.Alg != "RS256" || key == nil {
		return "refused: method or key"
	}
	hash := sha256.Sum256([]byte(parts[0] + "." + parts[1]))
	sig, err := b64.DecodeString(parts[2])
	if err != nil || rsa.VerifyPKCS1v15(key, crypto.SHA256, hash[:], sig) != nil {
		return "refused: signature"
	}
	switch {
	case payload.Iss != issuer:
		return "refused: issuer"
	//@ The question that access tokens could not answer.
	case payload.Aud != client:
		return "refused: made for " + payload.Aud
	case now >= payload.Exp:
		return "refused: too old"
	//@ The token must belong to the journey that this browser has begun.
	case payload.Nonce != nonce:
		return "refused: belongs to another login"
	}
	//@ The one key that stays the same.
	who := Person{payload.Iss, payload.Sub} // this pair is the person, not the mail address
	if number, old := s.accounts[who]; old {
		return fmt.Sprintf("account %d", number)
	}
	s.accounts[who] = len(s.accounts) + 1
	return fmt.Sprintf("account %d (new)", s.accounts[who])
}

func main() {
	login := newLoginServer()
	shop := &Shop{login: login, accounts: map[Person]int{}}
	random := make([]byte, 16)
	rand.Read(random) // this never fails
	n := b64.EncodeToString(random)
	fmt.Println("first visit:           ", shop.enter(login.idToken(n), n))
	fmt.Println("new mail address:      ", shop.enter(login.idToken(n, func(c *Claims) { c.Email = "asha.new@mail.example" }), n))
	fmt.Println("same mail, other person:", shop.enter(login.idToken(n, func(c *Claims) { c.Sub = "u-99001" }), n))
	fmt.Println("made for another shop: ", shop.enter(login.idToken(n, func(c *Claims) { c.Aud = "photo-app" }), n))
	fmt.Println("another login attempt: ", shop.enter(login.idToken("somebody-elses"), n))
	fmt.Println("yesterday:             ", shop.enter(login.idToken(n, func(c *Claims) { c.Exp = now - 86400 }), n))
	login.rotate("2026-12")
	fmt.Println("after a key change:    ", shop.enter(login.idToken(n), n), "| keys fetched", shop.fetched, "times")
	fake := newLoginServer()
	fmt.Println("signed by somebody else:", shop.enter(fake.idToken(n), n))
}
