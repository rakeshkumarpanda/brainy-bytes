//@note The curve P-256 is in the standard library. SignASN1 and VerifyASN1 take the fingerprint of the text, so the program hashes it first. A device without a key returns nil. In a project take the package github.com/go-webauthn/webauthn.
// A passkey in small: the device signs a random challenge together with the address of the page. The server keeps no secret.
package main

import (
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"log"
	"strings"
)

type Said struct {
	Challenge string `json:"challenge"`
	Origin    string `json:"origin"`
}

type Answer struct{ said, signature []byte }

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

type Device map[string]*ecdsa.PrivateKey // the phone and its browser

func (d Device) register(site string) *ecdsa.PublicKey {
	d[site] = must(ecdsa.GenerateKey(elliptic.P256(), rand.Reader))
	//@ The server gets only the public half. A stolen table of public keys opens nothing.
	return &d[site].PublicKey // only the public half leaves the device
}

func (d Device) sign(page, challenge string) *Answer {
	key, found := d[strings.TrimPrefix(page, "https://")]
	//@ The browser compares the address, not the tired human.
	if !found {
		return nil // there is no key for this address
	}
	said := must(json.Marshal(Said{challenge, page}))
	hash := sha256.Sum256(said)
	return &Answer{said, must(ecdsa.SignASN1(rand.Reader, key, hash[:]))}
}

const page = "https://shop.example"

type Server struct {
	public map[string]*ecdsa.PublicKey
	open   map[string]bool
}

func (s Server) challenge() string {
	random := make([]byte, 16)
	rand.Read(random) // this never fails
	c := hex.EncodeToString(random)
	s.open[c] = true
	return c
}

func (s Server) login(name string, answer *Answer) string {
	if answer == nil {
		return "no key for this page"
	}
	hash := sha256.Sum256(answer.said)
	if !ecdsa.VerifyASN1(s.public[name], hash[:], answer.signature) {
		return "refused: signature"
	}
	var said Said
	if err := json.Unmarshal(answer.said, &said); err != nil {
		return "refused: no JSON"
	}
	if said.Origin != page {
		return "refused: signed for " + said.Origin
	}
	if !s.open[said.Challenge] {
		return "refused: challenge unknown or used"
	}
	//@ A challenge is good for one login.
	delete(s.open, said.Challenge)
	return "welcome " + name
}

func main() {
	phone, other := Device{}, Device{}
	shop := Server{map[string]*ecdsa.PublicKey{"asha": phone.register("shop.example")}, map[string]bool{}}
	other.register("shop.example")

	answer := phone.sign("https://shop.example", shop.challenge())
	fmt.Println("her phone:                 ", shop.login("asha", answer))
	fmt.Println("the same answer once more: ", shop.login("asha", answer))
	fmt.Println("another phone:             ", shop.login("asha", other.sign("https://shop.example", shop.challenge())))
	fmt.Println("on a page that looks alike:", shop.login("asha", phone.sign("https://sh0p.example", shop.challenge())))
}
