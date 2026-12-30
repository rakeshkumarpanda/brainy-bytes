//@note The hash is an array of 32 bytes, a number that is far too large for an int. The loop takes the remainder byte by byte, as you do it on paper in a long division. The type big.Int of the standard library would do it too.
// Who gets the new checkout? The same person must get the same answer each time, on every server.
package main

import (
	"crypto/sha256"
	"fmt"
)

func bucket(flag, user string) int { // a number from 0 to 99 that never changes
	rest := 0
	for _, digit := range sha256.Sum256([]byte(flag + ":" + user)) {
		rest = (rest*256 + int(digit)) % 100
	}
	return rest
}

func isOn(flag, user string, percent int) bool {
	return bucket(flag, user) < percent
}

// group returns all users who have the flag.
func group(users []string, flag string, percent int) map[string]bool {
	on := map[string]bool{}
	for _, u := range users {
		if isOn(flag, u, percent) {
			on[u] = true
		}
	}
	return on
}

func inBoth(a, b map[string]bool) int {
	n := 0
	for u := range a {
		if b[u] {
			n++
		}
	}
	return n
}

func main() {
	var users []string
	for i := 1; i <= 2000; i++ {
		users = append(users, fmt.Sprintf("u%d", i))
	}
	fmt.Print("buckets for new-checkout: {")
	for i, u := range users[:5] {
		if i > 0 {
			fmt.Print(", ")
		}
		fmt.Printf("%s: %d", u, bucket("new-checkout", u))
	}
	fmt.Println("}")

	before := map[string]bool{}
	for _, percent := range []int{1, 5, 25, 100, 0} {
		now := group(users, "new-checkout", percent)
		lost := len(before) - inBoth(before, now)
		fmt.Printf("%3d percent: %4d users on, %4d of the earlier ones lost it\n", percent, len(now), lost)
		before = now
	}

	a := group(users, "new-checkout", 5)
	b := group(users, "new-search", 5)
	fmt.Println("in both 5 percent groups, name of the flag in the hash:", inBoth(a, b))
	c := group(users, "", 5)
	d := group(users, "", 5)
	fmt.Println("in both 5 percent groups, only the user in the hash   :", inBoth(c, d))
}
