//== starter
import "crypto/sha256"

type rule struct {
	percent       int
	always, never []string
}

// bucket is the number of a user from 0 to 99, ready for use.
func bucket(flag, user string) int {
	rest := 0
	for _, digit := range sha256.Sum256([]byte(flag + ":" + user)) {
		rest = (rest*256 + int(digit)) % 100
	}
	return rest
}

func isOn(flag, user string, settings map[string]rule) bool {
	// your code here
	panic("write the function isOn")
}
//== solution
import (
	"crypto/sha256"
	"slices"
)

type rule struct {
	percent       int
	always, never []string
}

// bucket is the number of a user from 0 to 99, ready for use.
func bucket(flag, user string) int {
	rest := 0
	for _, digit := range sha256.Sum256([]byte(flag + ":" + user)) {
		rest = (rest*256 + int(digit)) % 100
	}
	return rest
}

func isOn(flag, user string, settings map[string]rule) bool {
	r, known := settings[flag]
	if !known || slices.Contains(r.never, user) {
		return false
	}
	if slices.Contains(r.always, user) {
		return true
	}
	percent := r.percent
	if percent < 0 || percent > 100 {
		percent = 0
	}
	return bucket(flag, user) < percent
}
//== tests
isOn("new-checkout", "u1", map[string]rule{"new-checkout": {percent: 8}})
isOn("new-checkout", "u1", map[string]rule{"new-checkout": {percent: 7}})
isOn("other", "u1", map[string]rule{"new-checkout": {percent: 100}})
isOn("new-checkout", "u3", map[string]rule{"new-checkout": {percent: 0, always: []string{"u3"}}})
isOn("new-checkout", "u1", map[string]rule{"new-checkout": {percent: 100, always: []string{"u1"}, never: []string{"u1"}}})
isOn("new-checkout", "u1", map[string]rule{"new-checkout": {percent: 900}})
