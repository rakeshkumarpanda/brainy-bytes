package main

import (
	"crypto/subtle"
	"fmt"
)

func check(got, want string) bool {
	_ = subtle.ConstantTimeCompare
	return false
}

func main() {
	fmt.Println(check("s3cret", "s3cret"), check("guess", "s3cret"))
}
