//@note Everything comes from the standard library: crypto/sha256 calculates the hash, and encoding/binary reads its first four bytes as a number.
// From a counter to codes that show no order: write the number in base 62, after shuffling it with a secret.
package main

import (
	"crypto/sha256"
	"encoding/binary"
	"fmt"
)

const (
	letters = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
	space   = 62 * 62 * 62 * 62 * 62 * 62 * 62 // all codes with seven characters
	half    = 1 << 21
	secret  = "keep me in the vault"
)

func base62(number uint64, length int) string {
	out := make([]byte, length)
	for i := length - 1; i >= 0; i-- {
		out[i] = letters[number%62]
		number /= 62
	}
	return string(out)
}

func mix(step int, part uint64, secret string) uint64 {
	hash := sha256.Sum256(fmt.Appendf(nil, "%s/%d/%d", secret, step, part))
	return uint64(binary.BigEndian.Uint32(hash[:4])) % half
}

// shuffle is a Feistel network: every number below 2**42 gets a different number below 2**42.
func shuffle(number uint64, secret string, rounds ...int) uint64 {
	left, right := number/half, number%half
	for _, step := range rounds {
		left, right = right, left^mix(step, right, secret)
	}
	return right*half + left // the halves change places once more
}

func code(number uint64, secret string) uint64 {
	number = shuffle(number, secret, 0, 1, 2, 3)
	for number >= space { // 2**42 is a little larger than 62**7
		number = shuffle(number, secret, 0, 1, 2, 3)
	}
	return number
}

func main() {
	fmt.Println("125 in base 62:", base62(125, 2), "because 125 = 2 x 62 + 1")
	fmt.Println("number        plain     shuffled")
	for _, n := range []uint64{1_000_001, 1_000_002, 1_000_003} {
		fmt.Printf("%9d   %s      %s\n", n, base62(n, 7), base62(code(n, secret), 7))
	}
	back := shuffle(code(1_000_003, secret), secret, 3, 2, 1, 0) // the rounds in the other order
	for back >= space {
		back = shuffle(back, secret, 3, 2, 1, 0)
	}
	fmt.Println("with the secret we get back:", back)
}
