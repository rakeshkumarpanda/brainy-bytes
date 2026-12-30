//@note The package encoding/binary turns the counter into 8 bytes and reads the 4 bytes of the number, with the largest part first. This is what struct does in the Python version.
// The six digits in an authenticator app: a shared secret, the clock and one HMAC (RFC 6238).
package main

import (
	"crypto/hmac"
	"crypto/sha1"
	"encoding/binary"
	"fmt"
)

var secret = []byte("12345678901234567890") // the test secret of the RFC, never use it

func code(step int, digits int) string {
	mac := hmac.New(sha1.New, secret)
	mac.Write(binary.BigEndian.AppendUint64(nil, uint64(step)))
	h := mac.Sum(nil)
	start := h[len(h)-1] & 15 // the last half byte says where to look
	number := int(binary.BigEndian.Uint32(h[start:]) & 0x7FFFFFFF)
	size := 1
	for range digits {
		size *= 10
	}
	return fmt.Sprintf("%0*d", digits, number%size)
}

var used = -1

func check(typed string, now int) bool {
	for _, step := range []int{now / 30, now/30 - 1} { // now, or one step late
		if step > used && hmac.Equal([]byte(typed), []byte(code(step, 6))) {
			used = step // each code opens the door once
			return true
		}
	}
	return false
}

func main() {
	fmt.Println("test vector of the RFC at 59 s:", code(59/30, 8))
	phone := code(1000/30, 6)
	fmt.Println("the app shows", phone, "at second 1000")
	fmt.Println("typed at 1010:", check(phone, 1010))
	fmt.Println("the same code again at 1012:", check(phone, 1012))
	late := code(1030/30, 6)
	fmt.Println("a code from 1030, typed at 1055:", check(late, 1055))
	fmt.Println("a code from 1000, typed at 1100:", check(phone, 1100))
}
