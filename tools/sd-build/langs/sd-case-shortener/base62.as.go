//== starter
const letters = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

func encode(n int) string {
	// your code here
	return ""
}

// decode returns a pointer, because nil can then stand for None. &n is a pointer to the number n.
func decode(code string) *int {
	n := -1
	// your code here
	return &n
}
//== solution
import "strings"

const letters = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

func encode(n int) string {
	out := ""
	for {
		out = string(letters[n%62]) + out
		n /= 62
		if n == 0 {
			return out
		}
	}
}

// decode returns a pointer, because nil can then stand for None. &n is a pointer to the number n.
func decode(code string) *int {
	if code == "" {
		return nil
	}
	n := 0
	for _, c := range code {
		value := strings.IndexRune(letters, c)
		if value < 0 {
			return nil
		}
		n = n*62 + value
	}
	return &n
}
//== tests
encode(125)
encode(0)
decode("21")
bool(*decode(encode(6000000000)) == 6000000000)
decode("a-b")
decode("")
