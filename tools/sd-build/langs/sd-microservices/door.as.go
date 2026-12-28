//== starter
func route(path string, user int, plan map[string]int) string {
	// strings.HasPrefix tells whether a beginning fits.
	return ""
}
//== solution
import "strings"

func route(path string, user int, plan map[string]int) string {
	longest, percent := "", 0
	for p, share := range plan {
		if strings.HasPrefix(path, p) && len(p) > len(longest) {
			longest, percent = p, share
		}
	}
	if user%100 < percent {
		return "new"
	}
	return "old"
}
//== tests
route("/price/7", 105, map[string]int{"/price": 10})
route("/price/7", 110, map[string]int{"/price": 10})
route("/price/students", 5, map[string]int{"/price": 100, "/price/students": 0})
route("/basket", 5, map[string]int{"/price": 100})
route("/basket", 99, map[string]int{"/": 100})
