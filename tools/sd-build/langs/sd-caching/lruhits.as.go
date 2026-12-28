//== starter
func lruHits(reads []string, size int) int {
	// your code here
	return -1
}
//== solution
import "slices"

func lruHits(reads []string, size int) int {
	if size == 0 {
		return 0
	}
	var cache []string // the oldest key is at the front
	hits := 0
	for _, key := range reads {
		if at := slices.Index(cache, key); at >= 0 {
			hits++
			cache = slices.Delete(cache, at, at+1)
		} else if len(cache) == size {
			cache = cache[1:]
		}
		cache = append(cache, key) // used just now, so it stands at the back
	}
	return hits
}
//== tests
lruHits([]string{"A", "B", "C", "A", "D", "E", "A"}, 3)
lruHits([]string{"A", "A", "B", "A", "B", "C", "D", "A", "B", "E", "F", "A", "B"}, 3)
lruHits([]string{"A", "B", "A", "B"}, 1)
lruHits([]string{"A", "A", "A", "A"}, 0)
