package main

import (
	"fmt"
	"strings"

	"golang.org/x/crypto/bcrypt"
)

func main() {
	pw := []byte("correct horse battery staple")
	h1, _ := bcrypt.GenerateFromPassword(pw, bcrypt.DefaultCost)
	h2, _ := bcrypt.GenerateFromPassword(pw, bcrypt.DefaultCost)

	fmt.Println("starts with:", string(h1[:7]), "length:", len(h1))
	fmt.Println("same password, different hashes:", string(h1) != string(h2))
	fmt.Println("right password:", bcrypt.CompareHashAndPassword(h1, pw) == nil)
	err := bcrypt.CompareHashAndPassword(h1, []byte("wrong"))
	fmt.Println("wrong password:", strings.Contains(err.Error(), "not the hash"))
	fmt.Println("default cost:", bcrypt.DefaultCost)
}
