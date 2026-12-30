//== starter
func edgeTTL(header string) int {
	// your code here
	return -1
}
//== solution
import (
	"strconv"
	"strings"
)

func edgeTTL(header string) int {
	words := map[string]string{}
	for _, part := range strings.Split(strings.ToLower(header), ",") {
		name, value, _ := strings.Cut(strings.TrimSpace(part), "=")
		words[name] = value
	}
	for _, word := range []string{"private", "no-store", "no-cache"} {
		if _, found := words[word]; found {
			return 0
		}
	}
	for _, name := range []string{"s-maxage", "max-age"} {
		if seconds, err := strconv.Atoi(words[name]); err == nil {
			return seconds
		}
	}
	return 0 // neither of the two was there
}
//== tests
edgeTTL("public, max-age=10, s-maxage=60")
edgeTTL("Max-Age=300")
edgeTTL("private, max-age=600")
edgeTTL("max-age=60, no-cache")
edgeTTL("")
