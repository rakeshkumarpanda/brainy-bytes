//== starter
// keep returns a pointer, because nil can then mean that there is no limit. new(90) makes a pointer to 90.
func keep(status int, cacheControl string) *int {
	// your code here
	return new(0)
}
//== solution
import (
	"strconv"
	"strings"
)

// keep returns a pointer, because nil can then mean that there is no limit. new(90) makes a pointer to 90.
func keep(status int, cacheControl string) *int {
	var age *int
	for _, part := range strings.Split(strings.ToLower(cacheControl), ",") {
		part = strings.TrimSpace(part)
		if part == "no-store" || part == "no-cache" {
			return new(0)
		}
		if text, ok := strings.CutPrefix(part, "max-age="); ok {
			if seconds, err := strconv.Atoi(text); err == nil {
				age = &seconds
			}
		}
	}
	if age != nil || status == 301 || status == 308 {
		return age // nil if the header says nothing
	}
	return new(0)
}
//== tests
keep(301, "")
keep(302, "")
keep(302, "private, max-age=90")
keep(301, "no-store")
keep(308, "max-age=0")
keep(301, "Public, Max-Age=60")
