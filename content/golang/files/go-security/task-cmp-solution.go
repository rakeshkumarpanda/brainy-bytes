package main

import (
	"crypto/subtle"
	"fmt"
)

func check(got, want string) bool {
	return subtle.ConstantTimeCompare([]byte(got), []byte(want)) == 1
}

func main() {
	fmt.Println(check("s3cret", "s3cret"), check("guess", "s3cret"))
}
